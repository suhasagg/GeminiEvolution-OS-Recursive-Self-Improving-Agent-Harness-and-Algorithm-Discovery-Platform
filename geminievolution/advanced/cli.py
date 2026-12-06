import argparse,json,os,secrets
from pathlib import Path
from ..spec import Candidate,Algorithm
from .domains import discover
from .selfplay import curriculum
from .tpu import Job,place,metrics
from .distributed import evaluate_many
from .agents import GeminiBackend,search
from .memory import ResearchMemory

def main():
    p=argparse.ArgumentParser(description="Advanced bounded experiment tools")
    p.add_argument("--output",default="results/advanced.json")
    sub=p.add_subparsers(dest="cmd",required=True)
    d=sub.add_parser("domains");d.add_argument("--seed",type=int,default=42);d.add_argument("--holdout",type=int)
    s=sub.add_parser("selfplay");s.add_argument("--seed",type=int,default=42)
    r=sub.add_parser("distributed");r.add_argument("--backend",choices=["local","ray"],default="local");r.add_argument("--address")
    sub.add_parser("tpu")
    m=sub.add_parser("memory");m.add_argument("--db",default="research.db");m.add_argument("--question",default="packing")
    a=sub.add_parser("agents");a.add_argument("--models",required=True);a.add_argument("--tasks",type=int,default=3);a.add_argument("--calls",type=int,default=96)
    args=p.parse_args()
    if args.cmd=="domains":result=discover(args.seed,args.holdout if args.holdout is not None else secrets.randbits(63))
    elif args.cmd=="selfplay":
        c,result=curriculum(Candidate(),args.seed);result["candidate"]=c.to_dict()
    elif args.cmd=="distributed":result=evaluate_many([Candidate().to_dict(),Candidate(Algorithm("descending","best_fit")).to_dict()],42,8,args.backend,args.address)
    elif args.cmd=="tpu":
        jobs=[Job("a",4,16),Job("b",6,24),Job("c",8,16)]
        result={p:metrics(jobs,place(jobs,4,8,32,p)) for p in ("compact","spread")}
    elif args.cmd=="memory":
        db=ResearchMemory(args.db)
        try:
            a=db.put("First fit packing baseline.","local example");b=db.put("Best fit decreasing candidate.","local example");db.link(b,a,"derived_from")
            result=db.retrieve(args.question)
        finally:db.close()
    else:
        models=args.models.split(",");backend=GeminiBackend(os.environ["GEMINI_API_KEY"],models)
        try:result=search(models,backend,secrets.randbits(63),secrets.randbits(63),args.tasks,args.calls)
        finally:backend.close()
    path=Path(args.output);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
