"""Immutable, declarative candidate schema. No code strings or dynamic execution."""
from dataclasses import dataclass,asdict,replace
import hashlib,json,random
from typing import Literal

ORDERS=("input","descending","ascending")
PLACEMENTS=("first_fit","best_fit","worst_fit")
FEATURES=("size","remaining","used","index","exact")
@dataclass(frozen=True)
class Algorithm:
    order:str="input"
    placement:str="first_fit"
    weights:tuple[int,...]=(0,0,0,0,0)
    def __post_init__(self):
        if self.order not in ORDERS or self.placement not in (*PLACEMENTS,"weighted"):raise ValueError("invalid algorithm")
        if len(self.weights)!=len(FEATURES) or any(type(x)!=int or not -8<=x<=8 for x in self.weights):raise ValueError("invalid weights")

@dataclass(frozen=True)
class Harness:
    portfolio:int=1
    parallelism:int=1
    verify:bool=True
    selector:str="bins_then_work"
    def __post_init__(self):
        if type(self.portfolio)!=int or not 1<=self.portfolio<=4 or type(self.parallelism)!=int or not 1<=self.parallelism<=4:
            raise ValueError("invalid harness budget")
        if self.verify is not True or self.selector!="bins_then_work":raise ValueError("verification and selector are immutable")

@dataclass(frozen=True)
class Candidate:
    algorithm:Algorithm=Algorithm()
    harness:Harness=Harness()
    def to_dict(self):return asdict(self)
    @property
    def id(self):
        return hashlib.sha256(json.dumps(self.to_dict(),sort_keys=True,separators=(",",":")).encode()).hexdigest()
    @classmethod
    def from_dict(cls,obj):
        if not isinstance(obj,dict) or set(obj)!={"algorithm","harness"}:raise ValueError("invalid candidate")
        a=obj["algorithm"];h=obj["harness"]
        if not isinstance(a,dict) or set(a)!={"order","placement","weights"} or not isinstance(h,dict) or set(h)!={"portfolio","parallelism","verify","selector"}:raise ValueError("unknown/missing candidate field")
        if not isinstance(a["weights"],(list,tuple)):raise ValueError("invalid weights")
        return cls(Algorithm(a["order"],a["placement"],tuple(a["weights"])),Harness(**h))

def mutate(parent,rng):
    a=parent.algorithm;h=parent.harness;kind=rng.randrange(5)
    if kind==0:a=replace(a,order=rng.choice(ORDERS))
    elif kind==1:a=replace(a,placement=rng.choice((*PLACEMENTS,"weighted")))
    elif kind==2:
        w=list(a.weights);i=rng.randrange(len(w));w[i]=max(-8,min(8,w[i]+rng.choice((-2,-1,1,2))))
        a=replace(a,weights=tuple(w),placement="weighted")
    elif kind==3:h=replace(h,portfolio=rng.randint(1,4))
    else:h=replace(h,parallelism=rng.randint(1,4))
    return Candidate(a,h)

def crossover(a,b,rng):
    return Candidate(Algorithm(rng.choice((a.algorithm.order,b.algorithm.order)),
       rng.choice((a.algorithm.placement,b.algorithm.placement)),
       tuple(rng.choice((x,y)) for x,y in zip(a.algorithm.weights,b.algorithm.weights))),
       Harness(rng.choice((a.harness.portfolio,b.harness.portfolio)),rng.choice((a.harness.parallelism,b.harness.parallelism))))
