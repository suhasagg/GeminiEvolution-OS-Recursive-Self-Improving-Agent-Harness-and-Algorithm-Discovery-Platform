"""Bounded Gemini-powered solver/reviewer harness and prompt/model configuration search.
Exact synthetic answers are held by evaluator; no tools or credentials exposed to model.
"""
from dataclasses import dataclass,asdict
import json,random,re,hashlib
from .context import pack,conservative_units,usage,STYLES
from ..domain import Task,verify,Solution

@dataclass(frozen=True)
class AgentPolicy:
    model:str
    style:str="direct"
    samples:int=1
    review:bool=False
    def __post_init__(self):
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,100}",self.model) or self.style not in STYLES or type(self.samples)!=int or not 1<=self.samples<=3 or type(self.review)!=bool:
            raise ValueError("invalid agent policy")
    @property
    def id(self):return hashlib.sha256(json.dumps(asdict(self),sort_keys=True).encode()).hexdigest()

class GeminiBackend:
    def __init__(self,key,allowed_models):
        from google import genai
        from google.genai import types
        self.types=types;self.client=genai.Client(api_key=key,http_options=types.HttpOptions(timeout=30000))
        self.allowed=frozenset(allowed_models)
    def complete(self,model,system,user):
        if model not in self.allowed:raise ValueError("model not allowlisted")
        r=self.client.models.generate_content(model=model,contents=user,config=self.types.GenerateContentConfig(
          system_instruction=system,response_mime_type="application/json",max_output_tokens=1024,temperature=0))
        if not isinstance(r.text,str) or len(r.text)>16384:raise ValueError("invalid answer")
        return r.text,usage(r)
    def close(self):self.client.close()

class CallBudget:
    def __init__(self,limit):
        if not 1<=limit<=256:raise ValueError("call budget")
        self.limit=limit;self.used=0
    def call(self,backend,model,system,user):
        if self.used>=self.limit:raise RuntimeError("provider call budget exhausted")
        self.used+=1;return backend.complete(model,system,user)

def decode_answer(text,task):
    d=json.loads(text)
    if not isinstance(d,dict) or set(d)!={"bins"} or not isinstance(d["bins"],list):raise ValueError("bad answer")
    if len(d["bins"])>len(task.items) or any(not isinstance(b,list) or len(b)>len(task.items) for b in d["bins"]):raise ValueError("bad bins")
    if any(type(i)!=int for b in d["bins"] for i in b):raise ValueError("bad indices")
    s=Solution(tuple(tuple(b) for b in d["bins"]),0)
    if not verify(task,s):raise ValueError("unverified answer")
    return s

def solve_agent(task,policy,backend,budget):
    question=json.dumps({"capacity":task.capacity,"items":task.items,"instruction":"Return JSON object with bins of zero-based item indices. Minimize bins."})
    ctx=pack(question,[],8192,conservative_units,policy.style)
    options=[];telemetry=[];errors=0
    for _ in range(policy.samples):
        try:
            text,u=budget.call(backend,policy.model,ctx["system"],ctx["user"])
            telemetry.append(u);options.append(decode_answer(text,task))
        except (ValueError,TypeError,KeyError):errors+=1
    if policy.review and options:
        best=min(options,key=lambda s:len(s.bins))
        # Reviewer can suggest a different answer; cannot override independent verifier.
        q=json.dumps({"task":json.loads(question),"proposed_bins":best.bins,"instruction":"Check and improve; return only bins JSON."})
        try:
            text,u=budget.call(backend,policy.model,ctx["system"],q)
            telemetry.append(u);options.append(decode_answer(text,task))
        except (ValueError,TypeError,KeyError):errors+=1
    return (min(options,key=lambda s:(len(s.bins),s.bins)) if options else None),telemetry,errors

def fixture(seed,n):
    rng=random.Random(seed)
    return [Task(f"{seed}:{i}",20,tuple(rng.randint(1,19) for _ in range(10))) for i in range(n)]

def evaluate_policy(policy,ts,backend,budget):
    rows=[];telemetry=[];errors=0
    for t in ts:
        solution,u,e=solve_agent(t,policy,backend,budget);telemetry+=u;errors+=e
        rows.append({"id":t.id,"valid":solution is not None,"bins":len(solution.bins) if solution else None})
    totals={k:sum(v[k] for v in telemetry if isinstance(v.get(k),int)) if any(isinstance(v.get(k),int) for v in telemetry) else None
            for k in ("prompt_token_count","candidates_token_count","cached_content_token_count","total_token_count")}
    return {"policy":asdict(policy),"rows":rows,"invalid":sum(not x["valid"] for x in rows),"bins":sum(x["bins"] or 0 for x in rows),"errors":errors,"usage":totals}

def search(models,backend,train_seed,holdout_seed,n=3,limit=96,baseline=None):
    if train_seed==holdout_seed or not 1<=len(models)<=3 or not 2<=n<=8:raise ValueError("invalid search")
    models=tuple(dict.fromkeys(models));budget=CallBudget(limit)
    baseline=baseline or AgentPolicy(models[0])
    if baseline.model not in models:raise ValueError("baseline model not allowlisted")
    policies=list(dict.fromkeys([baseline]+[AgentPolicy(m,style,1,False) for m in models for style in STYLES]+[AgentPolicy(models[0],"verify",2,True)]))
    required=n*(sum(p.samples+int(p.review) for p in policies)+2*4)
    if required>limit:raise ValueError("insufficient declared provider call budget")
    train=fixture(train_seed,n);holdout=fixture(holdout_seed,n)
    reports=[evaluate_policy(p,train,backend,budget) for p in policies]
    def objective(r):return r["invalid"],r["bins"],r["usage"]["total_token_count"] if r["usage"]["total_token_count"] is not None else 10**12
    best=min(range(len(policies)),key=lambda i:objective(reports[i]))
    b=evaluate_policy(policies[0],holdout,backend,budget)
    c=evaluate_policy(policies[best],holdout,backend,budget)
    eligible=not b["invalid"] and not c["invalid"] and all(y["bins"]<=x["bins"] for x,y in zip(b["rows"],c["rows"])) and c["bins"]<b["bins"]
    return {"baseline":b,"candidate":c,"training":reports,"calls":budget.used,"eligible":eligible,
            "scope":"model selection and prompt/harness co-optimization, not weight training; independent holdout custody and approval required; no automatic promotion"}
