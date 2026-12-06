"""Explicit local/staging load test. No automatic deployment or external target discovery."""
import argparse,os,time,statistics,concurrent.futures,json
from urllib.parse import urlsplit
import httpx
def main():
    p=argparse.ArgumentParser();p.add_argument("--url",default="http://127.0.0.1:8080")
    p.add_argument("--requests",type=int,default=100);p.add_argument("--workers",type=int,default=4)
    p.add_argument("--confirm-authorized-target",action="store_true",required=True);a=p.parse_args()
    u=urlsplit(a.url)
    if u.scheme not in ("http","https") or u.username or u.password or u.query or u.fragment or u.path not in ("","/") or not u.hostname:raise ValueError("invalid origin")
    if u.scheme=="http" and u.hostname not in ("localhost","127.0.0.1","::1"):raise ValueError("HTTPS required")
    if not 1<=a.requests<=10000 or not 1<=a.workers<=32:raise ValueError("bounds")
    h={"Authorization":"Bearer "+os.environ["API_TOKEN"]};times=[];errors=0
    start=time.monotonic()
    with httpx.Client(timeout=10,follow_redirects=False,trust_env=False) as c:
        def one(_):
            t=time.perf_counter()
            try:
                r=c.post(a.url.rstrip("/")+"/v1/solve",headers=h,json={"capacity":10,"items":[6,4,7,3,5,5]})
                data=r.json();bins=data.get("bins",[])
                items=[6,4,7,3,5,5];ids=[i for b in bins for i in b]
                ok=r.status_code==200 and sorted(ids)==list(range(6)) and all(sum(items[i] for i in b)<=10 for b in bins)
            except Exception:ok=False
            return ok,(time.perf_counter()-t)*1000
        with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
            for ok,ms in pool.map(one,range(a.requests)):
                if ok:times.append(ms)
                else:errors+=1
    times.sort()
    def quantile(p):return times[min(len(times)-1,int(len(times)*p))] if times else None
    print(json.dumps({"requests":a.requests,"successes":len(times),"errors":errors,"successful_rps":len(times)/(time.monotonic()-start),"p50_ms":quantile(.5),"p95_ms":quantile(.95),"p99_ms":quantile(.99)},indent=2))
    if errors:raise SystemExit(1)
if __name__=="__main__":main()
