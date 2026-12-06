import json
import pytest
from geminievolution.spec import Candidate
from geminievolution.advanced.domains import ScheduleTask,schedule,schedule_score,exact_schedule,GraphTask,shortest,graph_oracle,discover
from geminievolution.advanced.selfplay import curriculum
from geminievolution.advanced.context import pack,conservative_units
from geminievolution.advanced.agents import AgentPolicy,CallBudget,solve_agent
from geminievolution.domain import Task,verify
from geminievolution.advanced.memory import ResearchMemory
from geminievolution.advanced.distributed import evaluate_many
from geminievolution.advanced.tpu import Job,place,metrics

def test_domains():
    t=ScheduleTask((3,3,2,2),2)
    assert exact_schedule(t)==5
    assert schedule_score(t,schedule(t))==5
    g=GraphTask(4,((0,1,3),(0,2,1),(2,1,1)),0)
    assert shortest(g,"heap")[0]==graph_oracle(g)==(0,2,1,None)
    assert shortest(g,"scan")[0]==graph_oracle(g)
    assert "shortest_path" in discover(42,99,4)
def test_selfplay():
    c,r=curriculum(Candidate(),5,2,3)
    assert isinstance(c,Candidate) and len(r["training_trace"])==2
    assert all(x["candidate"]<=x["baseline"] for x in r["training_trace"])
def test_context():
    a=pack("q",[{"id":"1","text":"hello"}],512,conservative_units)
    b=pack("other",[],512,conservative_units)
    assert a["prefix_sha256"]==b["prefix_sha256"]
    assert a["content_units"]<=512
def test_agent():
    class Stub:
        def complete(self,*args):
            return json.dumps({"bins":[[0,1],[2,3]]}),{"total_token_count":20}
    t=Task("x",10,(6,4,7,3));b=CallBudget(3)
    s,u,e=solve_agent(t,AgentPolicy("mock",review=True),Stub(),b)
    assert verify(t,s) and b.used==2 and e==0
def test_memory(tmp_path):
    m=ResearchMemory(str(tmp_path/"m.db"))
    try:
        a=m.put("graph packing","report",[1.,0.]);b=m.put("candidate","trace",[0.,1.])
        m.link(a,b,"derived_from")
        assert {x["id"] for x in m.retrieve("graph",[1.,0.],1)}=={a,b}
        skill=m.propose_skill(Candidate().to_dict(),[a])
        with pytest.raises(ValueError):m.skill(skill)
        m.approve(skill);assert m.skill(skill)==Candidate()
    finally:m.close()
def test_distributed_local():
    a=evaluate_many([Candidate().to_dict()],42,2)
    assert a[0]["score"]["valid"]
def test_tpu():
    jobs=[Job("a",4,16),Job("b",3,16)]
    p=place(jobs,2,4,32)
    assert metrics(jobs,p)["chips"]==7
