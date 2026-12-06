"""TPU-inspired topology placement simulator. No hardware access or performance claims."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Job:
    id:str
    chips:int
    memory_per_chip:int
    def __post_init__(self):
        if not self.id or not 1<=self.chips<=64 or not 1<=self.memory_per_chip<=1024:raise ValueError("invalid job")

def place(jobs,rows,cols,memory,policy="compact"):
    if policy not in ("compact","spread") or not 1<=rows<=16 or not 1<=cols<=16 or not 1<=memory<=1024 or len(jobs)>64:raise ValueError("invalid topology")
    if len({j.id for j in jobs})!=len(jobs):raise ValueError("duplicate job")
    free={(r,c) for r in range(rows) for c in range(cols)};out={}
    for j in sorted(jobs,key=lambda j:(-j.chips,j.id)):
        if j.memory_per_chip>memory or len(free)<j.chips:out[j.id]=[];continue
        if policy=="compact":
            candidates=[]
            for anchor in sorted(free):
                chosen=sorted(free,key=lambda p:(abs(p[0]-anchor[0])+abs(p[1]-anchor[1]),p))[:j.chips]
                cost=sum(abs(p[0]-anchor[0])+abs(p[1]-anchor[1]) for p in chosen)
                candidates.append((cost,chosen))
            _,chosen=min(candidates)
        else:chosen=sorted(free,key=lambda p:(p[1],p[0]))[:j.chips]
        out[j.id]=chosen;free.difference_update(chosen)
    verify(jobs,out,rows,cols,memory)
    return out

def verify(jobs,placements,rows,cols,memory):
    used=set()
    if set(placements)!={j.id for j in jobs}:raise ValueError("missing job")
    for j in jobs:
        p=placements[j.id]
        if not p:continue
        if len(p)!=j.chips or j.memory_per_chip>memory:raise ValueError("capacity violation")
        for a in p:
            if a in used or not (0<=a[0]<rows and 0<=a[1]<cols):raise ValueError("placement overlap")
            used.add(a)
    return True

def metrics(jobs,placements):
    distance=0
    for p in placements.values():
        if p:
            distance+=sum(abs(a[0]-b[0])+abs(a[1]-b[1]) for i,a in enumerate(p) for b in p[i+1:])
    return {"placed":sum(bool(p) for p in placements.values()),"chips":sum(len(p) for p in placements.values()),"pairwise_manhattan":distance,"scope":"synthetic topology proxy, not measured TPU latency"}
