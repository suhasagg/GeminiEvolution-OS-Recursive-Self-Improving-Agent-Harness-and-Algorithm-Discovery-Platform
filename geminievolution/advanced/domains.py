"""Additional verified algorithm domains: scheduling and graph shortest paths."""
from dataclasses import dataclass
import heapq,random
from collections import deque

@dataclass(frozen=True)
class ScheduleTask:
    durations:tuple[int,...]
    workers:int
    def __post_init__(self):
        if not 1<=self.workers<=32 or not 1<=len(self.durations)<=128 or any(type(x)!=int or not 1<=x<=10000 for x in self.durations):
            raise ValueError("invalid schedule")

def schedule(task,order="descending",placement="least_loaded"):
    if order not in ("input","descending","ascending") or placement not in ("least_loaded","round_robin"):raise ValueError("unknown policy")
    ids=list(range(len(task.durations)))
    if order!="input":ids.sort(key=lambda i:task.durations[i],reverse=order=="descending")
    groups=[[] for _ in range(task.workers)];loads=[0]*task.workers
    for n,i in enumerate(ids):
        j=min(range(task.workers),key=lambda j:(loads[j],j)) if placement=="least_loaded" else n%task.workers
        groups[j].append(i);loads[j]+=task.durations[i]
    return tuple(tuple(x) for x in groups)

def schedule_score(task,groups):
    if len(groups)!=task.workers or sorted(i for g in groups for i in g)!=list(range(len(task.durations))):raise ValueError("invalid schedule assignment")
    return max(sum(task.durations[i] for i in g) for g in groups)

def exact_schedule(task):
    """Small exact branch-and-bound oracle, intentionally limited."""
    if len(task.durations)>12 or task.workers>4:raise ValueError("oracle size limit")
    vals=sorted(task.durations,reverse=True);loads=[0]*task.workers
    best=schedule_score(task,schedule(task))
    def visit(i):
        nonlocal best
        if i==len(vals):best=min(best,max(loads));return
        seen=set()
        for w in range(task.workers):
            if loads[w] in seen or loads[w]+vals[i]>=best:continue
            seen.add(loads[w]);loads[w]+=vals[i];visit(i+1);loads[w]-=vals[i]
    visit(0);return best

@dataclass(frozen=True)
class GraphTask:
    nodes:int
    edges:tuple[tuple[int,int,int],...]
    source:int
    def __post_init__(self):
        if not 1<=self.nodes<=128 or not 0<=self.source<self.nodes or len(self.edges)>4096:raise ValueError("invalid graph")
        if any(not(0<=a<self.nodes and 0<=b<self.nodes and 0<=w<=10000) for a,b,w in self.edges):raise ValueError("invalid edge")

def shortest(task,policy="heap"):
    if policy not in ("heap","scan"):raise ValueError("unknown policy")
    adj=[[] for _ in range(task.nodes)]
    for a,b,w in task.edges:adj[a].append((b,w))
    dist=[float("inf")]*task.nodes;dist[task.source]=0;work=0
    if policy=="heap":
        q=[(0,task.source)]
        while q:
            d,u=heapq.heappop(q);work+=1
            if d!=dist[u]:continue
            for v,w in adj[u]:
                work+=1
                if d+w<dist[v]:dist[v]=d+w;heapq.heappush(q,(d+w,v))
    else:
        unseen=set(range(task.nodes))
        while unseen:
            work+=len(unseen);u=min(unseen,key=lambda x:(dist[x],x));unseen.remove(u)
            if dist[u]==float("inf"):break
            for v,w in adj[u]:
                work+=1
                if dist[u]+w<dist[v]:dist[v]=dist[u]+w
    return tuple(None if x==float("inf") else x for x in dist),work

def graph_oracle(task):
    """Independent Bellman-Ford on bounded nonnegative input."""
    d=[None]*task.nodes;d[task.source]=0
    for _ in range(task.nodes-1):
        changed=False
        for a,b,w in task.edges:
            if d[a] is not None and (d[b] is None or d[a]+w<d[b]):
                d[b]=d[a]+w;changed=True
        if not changed:break
    return tuple(d)

def fixtures(seed,count=24):
    if not 1<=count<=64:raise ValueError("fixture limit")
    rng=random.Random(seed)
    schedules=[];graphs=[]
    for _ in range(count):
        schedules.append(ScheduleTask(tuple(rng.randint(1,200) for _ in range(rng.randint(16,48))),rng.randint(2,8)))
        n=rng.randint(12,40)
        edges=tuple((rng.randrange(n),rng.randrange(n),rng.randrange(50)) for _ in range(n*4))
        graphs.append(GraphTask(n,edges,rng.randrange(n)))
    return schedules,graphs

def discover(train_seed,holdout_seed,count=24):
    if train_seed==holdout_seed:raise ValueError("different seeds required")
    st,gt=fixtures(train_seed,count);sh,gh=fixtures(holdout_seed,count)
    def sched_results(policy,ts):return [schedule_score(t,schedule(t,*policy)) for t in ts]
    policies=[(o,p) for o in ("input","descending","ascending") for p in ("least_loaded","round_robin")]
    base=policies[0];winner=min(policies,key=lambda p:(sum(sched_results(p,st)),p))
    a,b=sched_results(base,sh),sched_results(winner,sh)
    def graph_results(policy,ts):
        work=[]
        for t in ts:
            d,w=shortest(t,policy)
            if d!=graph_oracle(t):raise ValueError("oracle mismatch")
            work.append(w)
        return work
    gbase="scan";gw=min(("scan","heap"),key=lambda p:(sum(graph_results(p,gt)),p))
    x,y=graph_results(gbase,gh),graph_results(gw,gh)
    return {"scheduling":{"candidate":winner,"baseline":base,"holdout_baseline":sum(a),"holdout_candidate":sum(b),"eligible":all(v<=u for u,v in zip(a,b)) and sum(b)<sum(a)},
            "shortest_path":{"candidate":gw,"baseline":gbase,"holdout_baseline_work":sum(x),"holdout_candidate_work":sum(y),"eligible":all(v<=u for u,v in zip(x,y)) and sum(y)<sum(x)},
            "scope":"synthetic fixtures; read-only report, not an active revision"}
