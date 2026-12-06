import argparse,json,os,secrets
from pathlib import Path
from .registry import Registry
from .evolution import evolve
from .provider import GeminiProposer

def main():
    p=argparse.ArgumentParser(description="Bounded GeminiEvolution OS")
    p.add_argument("--db",default=os.getenv("STATE_DB","evolution.db"))
    sub=p.add_subparsers(dest="command",required=True)
    e=sub.add_parser("evolve")
    e.add_argument("--train-seed",type=int,default=42);e.add_argument("--holdout-seed",type=int)
    e.add_argument("--generations",type=int,default=4);e.add_argument("--population",type=int,default=8)
    e.add_argument("--tasks",type=int,default=24);e.add_argument("--gemini",action="store_true")
    e.add_argument("--output",default="results/run.json")
    e.add_argument("--backend",choices=["local","ray"],default="local");e.add_argument("--ray-address")
    a=sub.add_parser("promote");a.add_argument("--run",required=True);a.add_argument("--expected",required=True)
    b=sub.add_parser("rollback");b.add_argument("--expected",required=True)
    sub.add_parser("status")
    r=Registry(p.parse_args().db);args=p.parse_args();provider=None
    try:
        if args.command=="evolve":
            if args.gemini:provider=GeminiProposer(os.environ["GEMINI_MODEL"],os.environ["GEMINI_API_KEY"])
            seed=args.holdout_seed if args.holdout_seed is not None else secrets.randbits(63)
            result=evolve(r,args.train_seed,seed,args.generations,args.population,args.tasks,provider,backend=args.backend,ray_address=args.ray_address)
            path=Path(args.output);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(result,indent=2)+"\n")
        elif args.command=="promote":result={"active":r.promote(args.run,args.expected)}
        elif args.command=="rollback":result={"active":r.rollback(args.expected)}
        else:result={"active":r.active(),"runs":r.history()}
        print(json.dumps(result,indent=2))
    finally:
        if provider:provider.close()
        r.close()
if __name__=="__main__":main()
