import sqlite3
import pytest
from geminievolution.spec import Candidate,Algorithm,Harness
from geminievolution.domain import Task,solve,run_harness,verify,tasks,Solution
from geminievolution.evaluator import evaluate,gate
from geminievolution.registry import Registry
from geminievolution.evolution import evolve
from geminievolution.memory import neighborhood

def test_candidate_rejects_untrusted_fields():
    d=Candidate().to_dict();d["shell"]="echo test"
    with pytest.raises(ValueError):Candidate.from_dict(d)
    with pytest.raises(ValueError):Harness(verify=False)
    with pytest.raises(ValueError):Algorithm(weights=(100,0,0,0,0))
def test_solver_and_verifier():
    t=Task("x",10,(6,4,7,3,5,5))
    s=run_harness(t,Candidate(Algorithm("descending","best_fit"),Harness(4,2)))
    assert verify(t,s) and len(s.bins)==3
    assert not verify(t,Solution(((0,0),),0))
def test_gate():
    t=tasks(22,8);a=evaluate(Candidate(),t)
    assert a.valid
    assert not gate(a,a)[0]
def test_registry_and_rollback(tmp_path):
    r=Registry(str(tmp_path/"x.db"))
    try:
        base=r.active();c=Candidate(Algorithm("descending","best_fit"))
        r.save("r",base,c,{"fixture":True},True)
        assert r.promote("r",base)==c.id
        assert neighborhood(r,c.id)["edges"]
        with pytest.raises(ValueError):r.promote("r",base)
        assert r.rollback(c.id)==base
    finally:r.close()
def test_evolution_consumes_holdout(tmp_path):
    r=Registry(str(tmp_path/"x.db"))
    try:
        report=evolve(r,42,91,generations=2,population=4,task_count=8)
        assert report["holdout_baseline"]["tasks"]==8
        assert len(report["training_trace"])==2
        assert r.active()==Candidate().id
        with pytest.raises(ValueError):evolve(r,43,91,2,4,8)
    finally:r.close()
def test_failed_run_cannot_promote(tmp_path):
    r=Registry(str(tmp_path/"x.db"))
    try:
        base=r.active();r.save("x",base,Candidate(Algorithm("ascending","worst_fit")),{},False)
        with pytest.raises(ValueError):r.promote("x",base)
    finally:r.close()
