"""Deterministic work and packing quality gates; latency is observational."""
from dataclasses import dataclass,asdict
import time,statistics,random
from .domain import run_harness,verify,lower_bound
@dataclass(frozen=True)
class Score:
    tasks:int
    valid:bool
    bins:int
    lower_bound:int
    work:int
    median_ms:float
    rows:tuple
    def summary(self):return {k:v for k,v in asdict(self).items() if k!="rows"}
    @property
    def objective(self):return (not self.valid,self.bins,self.work)

def evaluate(candidate,tasks):
    bins=work=bound=0;times=[];rows=[]
    try:
        for task in tasks:
            t=time.perf_counter()
            s=run_harness(task,candidate);times.append((time.perf_counter()-t)*1000)
            if not verify(task,s):raise ValueError("invalid output")
            b=len(s.bins);lb=lower_bound(task)
            bins+=b;work+=s.work;bound+=lb
            rows.append((task.id,b,s.work))
    except Exception:
        return Score(len(tasks),False,bins,bound,work,statistics.median(times) if times else 0.,tuple(rows))
    return Score(len(tasks),True,bins,bound,work,statistics.median(times),tuple(rows))

def gate(base,new,max_work_ratio=1.25):
    if not base.valid or not new.valid or base.tasks!=new.tasks or len(base.rows)!=base.tasks or len(new.rows)!=new.tasks:
        return False,"invalid or incomplete evaluation"
    if [x[0] for x in base.rows]!=[x[0] for x in new.rows]:return False,"different tasks"
    if any(b[1]<n[1] for b,n in zip(base.rows,new.rows)):
        return False,"per-task packing regression"
    if new.work>max(1,base.work)*max_work_ratio:return False,"work budget regression"
    if (new.bins,new.work)>=(base.bins,base.work):return False,"no strict improvement"
    return True,"correct, non-regressing packing and improved objective"

def paired_bootstrap(base,new,seed=0,samples=1000):
    if not base.valid or not new.valid or not base.rows or [x[0] for x in base.rows]!=[x[0] for x in new.rows]:
        raise ValueError("unpaired results")
    diffs=[a[1]-b[1] for a,b in zip(base.rows,new.rows)]
    rng=random.Random(seed)
    vals=sorted(statistics.mean(rng.choices(diffs,k=len(diffs))) for _ in range(samples))
    return {"mean_bins_saved":statistics.mean(diffs),"bootstrap_95":[vals[int(samples*.025)],vals[min(samples-1,int(samples*.975))]],"interpretation":"descriptive interval on synthetic paired tasks; not external generalization"}
