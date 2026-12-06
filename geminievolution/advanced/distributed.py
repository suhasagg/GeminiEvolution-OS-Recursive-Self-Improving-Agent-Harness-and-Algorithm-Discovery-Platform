"""Optional Ray task fanout. Trusted fixed evaluator only, no model-generated code."""
from ..spec import Candidate
from ..domain import tasks
from ..evaluator import evaluate

def evaluate_spec(spec,seed,count):
    c=Candidate.from_dict(spec)
    return {"id":c.id,"score":evaluate(c,tasks(seed,count)).summary()}

def evaluate_many(specs,seed,count,backend="local",address=None):
    if not 1<=len(specs)<=24 or not 1<=count<=64:raise ValueError("experiment budget")
    clean=[Candidate.from_dict(s).to_dict() for s in specs]
    if backend=="local":return [evaluate_spec(s,seed,count) for s in clean]
    if backend!="ray":raise ValueError("unknown backend")
    import ray
    owned=not ray.is_initialized()
    if owned:ray.init(address=address,num_cpus=4 if not address else None,include_dashboard=False)
    worker=ray.remote(num_cpus=1,max_retries=0)(evaluate_spec)
    refs=[]
    try:
        refs=[worker.remote(s,seed,count) for s in clean]
        return ray.get(refs,timeout=180)
    finally:
        for r in refs:
            try:ray.cancel(r,force=True)
            except Exception:pass
        if owned:ray.shutdown()
