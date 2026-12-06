"""Gemini proposes declarative candidates only. Model never sees held-out tasks."""
import json,os,re
from .spec import Candidate

class GeminiProposer:
    def __init__(self,model,api_key,max_output_tokens=1024):
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,100}",model):raise ValueError("invalid model")
        from google import genai
        from google.genai import types
        self.client=genai.Client(api_key=api_key,http_options=types.HttpOptions(timeout=30000))
        self.model=model;self.types=types;self.max_output_tokens=max_output_tokens
    def propose(self,parent,training_summary):
        schema={"type":"object","properties":{
          "algorithm":{"type":"object","properties":{"order":{"type":"string","enum":["input","descending","ascending"]},"placement":{"type":"string","enum":["first_fit","best_fit","worst_fit","weighted"]},"weights":{"type":"array","items":{"type":"integer"},"minItems":5,"maxItems":5}},"required":["order","placement","weights"]},
          "harness":{"type":"object","properties":{"portfolio":{"type":"integer"},"parallelism":{"type":"integer"},"verify":{"type":"boolean"},"selector":{"type":"string","enum":["bins_then_work"]}},"required":["portfolio","parallelism","verify","selector"]}},"required":["algorithm","harness"]}
        prompt=("Propose a new bin-packing algorithm and harness policy. Optimize bins and work, not privileged code. "
          "Choose only schema fields. weights correspond to size, remaining after placement, used capacity, bin index, exact fit. "
          "Each weight -8..8. portfolio and parallelism 1..4; verify must be true. "
          "Only training aggregate is available. Parent and training summary: "+json.dumps({"parent":parent.to_dict(),"summary":training_summary}))
        r=self.client.models.generate_content(model=self.model,contents=prompt,
          config=self.types.GenerateContentConfig(response_mime_type="application/json",response_json_schema=schema,max_output_tokens=self.max_output_tokens,temperature=.7))
        text=r.text
        if not isinstance(text,str) or len(text)>16384:raise ValueError("invalid provider result")
        return Candidate.from_dict(json.loads(text))
    def close(self):self.client.close()
