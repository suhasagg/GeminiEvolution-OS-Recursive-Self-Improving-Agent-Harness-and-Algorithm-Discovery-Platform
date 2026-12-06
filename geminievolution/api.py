"""Read/solve service; evolution and promotion are separate operator CLI actions."""
import os,hmac
from contextlib import asynccontextmanager
from fastapi import FastAPI,Request,HTTPException,Depends
from pydantic import BaseModel,Field,ConfigDict
from .registry import Registry
from .domain import Task,run_harness,verify

@asynccontextmanager
async def lifespan(app):
    token=os.environ["API_TOKEN"]
    if len(token)<32:raise ValueError("API_TOKEN must have at least 32 characters")
    app.state.token=token;app.state.reg=Registry(os.getenv("STATE_DB","evolution.db"))
    try:yield
    finally:app.state.reg.close()
app=FastAPI(title="GeminiEvolution OS",lifespan=lifespan)
async def auth(request:Request):
    if not hmac.compare_digest(request.headers.get("authorization","").encode(),("Bearer "+request.app.state.token).encode()):
        raise HTTPException(401,"unauthorized")
class Solve(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    capacity:int=Field(ge=1,le=10000)
    items:list[int]=Field(min_length=1,max_length=512)
@app.get("/healthz")
def health():return {"status":"ok"}
@app.get("/v1/status",dependencies=[Depends(auth)])
def status(request:Request):
    reg=request.app.state.reg;return {"active":reg.active(),"runs":reg.history(20)}
@app.get("/v1/runs/{run}",dependencies=[Depends(auth)])
def report(run:str,request:Request):
    try:return request.app.state.reg.report(run)
    except KeyError:raise HTTPException(404,"not found")
@app.post("/v1/solve",dependencies=[Depends(auth)])
def solve(body:Solve,request:Request):
    reg=request.app.state.reg;id=reg.active();candidate=reg.get(id)
    try:t=Task("api",body.capacity,tuple(body.items))
    except ValueError:raise HTTPException(400,"invalid task")
    s=run_harness(t,candidate)
    if not verify(t,s):raise HTTPException(500,"verification failed")
    return {"candidate":id,"bins":s.bins,"bin_count":len(s.bins),"work":s.work}
