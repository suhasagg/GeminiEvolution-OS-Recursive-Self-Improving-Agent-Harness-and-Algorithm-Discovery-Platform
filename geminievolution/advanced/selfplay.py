"""Bounded adversarial curriculum on the existing packing domain."""
import random
from ..domain import Task,run_harness,verify,lower_bound
from ..spec import Candidate,mutate

def challenge(rng,capacity=100,length=48):
    # Trusted distributions, no arbitrary generated code.
    if not 8<=length<=96:raise ValueError("length bound")
    pivot=rng.randint(32,68)
    items=tuple(rng.choice((pivot,capacity-pivot,rng.randint(1,capacity))) for _ in range(length))
    return Task("challenge-"+str(rng.getrandbits(64)),capacity,items)

def curriculum(parent,seed,rounds=4,challengers=8):
    if not 1<=rounds<=8 or not 2<=challengers<=16:raise ValueError("budget")
    rng=random.Random(seed);pool=[];current=parent;trace=[]
    def gap(c,t):
        s=run_harness(t,c)
        if not verify(t,s):raise ValueError("verification failed")
        return len(s.bins)-lower_bound(t),s.work
    for i in range(rounds):
        candidates=[challenge(rng) for _ in range(challengers)]
        hard=max(candidates,key=lambda t:gap(current,t))
        pool.append(hard)
        options=[current]+[mutate(current,rng) for _ in range(challengers)]
        def score(c):
            vals=[gap(c,t) for t in pool];return sum(x[0] for x in vals),sum(x[1] for x in vals)
        selected=min(options,key=lambda c:(score(c),c.id))
        trace.append({"round":i,"challenger":hard.id,"baseline":score(current),"candidate":score(selected),"revision":selected.id})
        current=selected
    return current,{"training_trace":trace,"scope":"adversarial curriculum only; not holdout or approval"}
