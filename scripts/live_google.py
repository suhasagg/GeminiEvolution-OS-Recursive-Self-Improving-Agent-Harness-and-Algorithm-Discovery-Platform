"""Explicit live test. Requires paid provider access, never executes on ordinary push."""
import os
from geminievolution.provider import GeminiProposer
from geminievolution.spec import Candidate
from geminievolution.advanced.agents import GeminiBackend,AgentPolicy,CallBudget,solve_agent
from geminievolution.domain import Task,verify
from geminievolution.adk_agent import create_agent
from geminievolution.advanced.context import usage

def main():
    model=os.environ["GEMINI_MODEL"];key=os.environ["GEMINI_API_KEY"]
    proposer=GeminiProposer(model,key)
    try:
        c=proposer.propose(Candidate(),{"tasks":8,"valid":True,"bins":100,"work":300})
        assert isinstance(c,Candidate)
    finally:proposer.close()
    b=GeminiBackend(key,[model])
    try:
        task=Task("live",10,(6,4,7,3))
        solution,telemetry,errors=solve_agent(task,AgentPolicy(model,review=True),b,CallBudget(2))
        assert solution is not None and verify(task,solution)
        print({"verified":True,"usage":telemetry,"errors":errors})
    finally:b.close()
    # Validate ADK construction and its actual trusted tool separately.
    from geminievolution.adk_agent import pack_items
    agent=create_agent()
    result=pack_items(10,[6,4,7,3])
    assert agent.name=="gemini_evolution" and "bins" in result
    print("ADK factory and local tool validated; not a full live ADK conversation.")
if __name__=="__main__":main()
