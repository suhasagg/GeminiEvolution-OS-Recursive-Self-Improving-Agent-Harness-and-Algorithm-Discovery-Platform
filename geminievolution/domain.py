"""Constrained bin-packing discovery domain. All outputs are independently checked."""
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor
import math,random
from .spec import Algorithm,Candidate

@dataclass(frozen=True)
class Task:
    id:str
    capacity:int
    items:tuple[int,...]
    def __post_init__(self):
        if type(self.capacity)!=int or not 1<=self.capacity<=10000 or not 1<=len(self.items)<=512 or any(type(x)!=int or not 1<=x<=self.capacity for x in self.items):
            raise ValueError("invalid task")

@dataclass(frozen=True)
class Solution:
    bins:tuple[tuple[int,...],...]
    work:int

def verify(task,solution):
    ids=[i for b in solution.bins for i in b]
    if any(type(i)!=int for i in ids) or sorted(ids)!=list(range(len(task.items))):return False
    return all(b and sum(task.items[i] for i in b)<=task.capacity for b in solution.bins) and solution.work>=0

def solve(task,a):
    order=list(range(len(task.items)))
    if a.order!="input":order.sort(key=lambda i:task.items[i],reverse=a.order=="descending")
    bins=[];remaining=[];work=0
    for i in order:
        size=task.items[i];choices=[]
        for j,r in enumerate(remaining):
            work+=1
            if r<size:continue
            if a.placement=="first_fit":choices=[(0,j)];break
            if a.placement=="best_fit":score=r-size
            elif a.placement=="worst_fit":score=-(r-size)
            else:
                features=(size,r-size,task.capacity-r,j,int(r==size))
                score=sum(x*y for x,y in zip(a.weights,features))
            choices.append((score,j))
        if choices:
            _,j=min(choices);bins[j].append(i);remaining[j]-=size
        else:bins.append([i]);remaining.append(task.capacity-size)
    return Solution(tuple(tuple(b) for b in bins),work)

def run_harness(task,candidate):
    alternatives=[candidate.algorithm,Algorithm("descending","best_fit"),Algorithm("descending","first_fit"),Algorithm("ascending","worst_fit")]
    unique=list(dict.fromkeys(alternatives))[:candidate.harness.portfolio]
    if candidate.harness.parallelism>1 and len(unique)>1:
        with ThreadPoolExecutor(max_workers=min(candidate.harness.parallelism,len(unique))) as pool:
            sols=list(pool.map(lambda a:solve(task,a),unique))
    else:sols=[solve(task,a) for a in unique]
    if not all(verify(task,s) for s in sols):raise ValueError("candidate correctness failed")
    best=min(sols,key=lambda s:(len(s.bins),s.work,s.bins))
    return Solution(best.bins,sum(s.work for s in sols))

def tasks(seed,n):
    if not 1<=n<=256:raise ValueError("task count limit")
    rng=random.Random(seed);out=[]
    for k in range(n):
        capacity=rng.choice((64,100,128));length=rng.randint(32,96)
        mode=k%4
        if mode==0:items=[rng.randint(1,capacity) for _ in range(length)]
        elif mode==1:items=[rng.randint(capacity//3,capacity//2+3) for _ in range(length)]
        elif mode==2:items=[rng.randint(1,capacity//8) if i%2 else rng.randint(capacity//2,capacity-1) for i in range(length)]
        else:items=[rng.choice((capacity//4,capacity//2,capacity//3,capacity//6)) for _ in range(length)]
        out.append(Task(f"{seed}:{k}",capacity,tuple(items)))
    return out

def lower_bound(task):return math.ceil(sum(task.items)/task.capacity)
