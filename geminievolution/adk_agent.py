"""Optional Google ADK adapter; only a fixed read/solve tool, no deployment rights."""
import os
from google.adk.agents import Agent
from .registry import Registry
from .domain import Task,run_harness,verify

def pack_items(capacity:int,items:list[int])->dict:
    """Pack bounded integer item sizes using the approved algorithm revision."""
    r=Registry(os.getenv("STATE_DB","evolution.db"))
    try:
        rev=r.active();t=Task("adk",capacity,tuple(items));s=run_harness(t,r.get(rev))
        if not verify(t,s):return {"error":"verification failed"}
        return {"revision":rev,"bins":[list(b) for b in s.bins],"work":s.work}
    except ValueError:return {"error":"invalid task"}
    finally:r.close()
def create_agent():
    return Agent(name="gemini_evolution",model=os.environ["GEMINI_MODEL"],description="Approved bounded packing solver",instruction="Use pack_items for bin packing; report item indices and do not invent results.",tools=[pack_items])
