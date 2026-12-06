import pytest
from geminievolution.spec import Candidate
from geminievolution.advanced.distributed import evaluate_many

def test_ray_local():
    pytest.importorskip("ray")
    local=evaluate_many([Candidate().to_dict()],42,2)
    remote=evaluate_many([Candidate().to_dict()],42,2,"ray")
    for a,b in zip(local,remote):
        assert a["id"]==b["id"]
        assert {k:v for k,v in a["score"].items() if k!="median_ms"}=={k:v for k,v in b["score"].items() if k!="median_ms"}
