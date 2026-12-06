"""Durable versioned LLM harness revisions with separate operator approval."""
import sqlite3,json,time,uuid,hashlib
from dataclasses import asdict
from .agents import AgentPolicy,search

class AgentRegistry:
    def __init__(self,path,initial_model):
        self.db=sqlite3.connect(path,timeout=10)
        initial=AgentPolicy(initial_model)
        with self.db:
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("CREATE TABLE IF NOT EXISTS agent_state(id INTEGER PRIMARY KEY CHECK(id=1),spec TEXT NOT NULL)")
            self.db.execute("CREATE TABLE IF NOT EXISTS agent_runs(id TEXT PRIMARY KEY,baseline TEXT NOT NULL,candidate TEXT,report TEXT,passed INTEGER DEFAULT 0,holdout TEXT UNIQUE NOT NULL)")
            self.db.execute("CREATE TABLE IF NOT EXISTS agent_events(seq INTEGER PRIMARY KEY AUTOINCREMENT,old TEXT NOT NULL,new TEXT NOT NULL,run TEXT,action TEXT NOT NULL,created REAL)")
            self.db.execute("INSERT OR IGNORE INTO agent_state VALUES(1,?)",(json.dumps(asdict(initial)),))
    def active(self):
        return AgentPolicy(**json.loads(self.db.execute("SELECT spec FROM agent_state WHERE id=1").fetchone()[0]))
    def experiment(self,models,backend,train_seed,holdout_seed,n=3,limit=96):
        base=self.active();run=uuid.uuid4().hex;fingerprint=hashlib.sha256(str(holdout_seed).encode()).hexdigest()
        with self.db:
            self.db.execute("INSERT INTO agent_runs(id,baseline,holdout) VALUES(?,?,?)",(run,base.id,fingerprint))
        r=search(models,backend,train_seed,holdout_seed,n,limit,base)
        c=AgentPolicy(**r["candidate"]["policy"])
        r.update({"run":run,"baseline_id":base.id,"candidate_id":c.id,"holdout_fingerprint":fingerprint})
        with self.db:
            self.db.execute("UPDATE agent_runs SET candidate=?,report=?,passed=? WHERE id=?",(json.dumps(asdict(c)),json.dumps(r,allow_nan=False),int(r["eligible"]),run))
        return r
    def promote(self,run,expected):
        try:
            self.db.execute("BEGIN IMMEDIATE")
            old=self.active()
            if old.id!=expected:raise ValueError("stale active revision")
            row=self.db.execute("SELECT baseline,candidate,passed FROM agent_runs WHERE id=?",(run,)).fetchone()
            if not row or row[0]!=expected or not row[2]:raise ValueError("run not eligible")
            new=AgentPolicy(**json.loads(row[1]))
            if new.id==old.id:raise ValueError("unchanged revision")
            self.db.execute("UPDATE agent_state SET spec=? WHERE id=1",(row[1],))
            self.db.execute("INSERT INTO agent_events(old,new,run,action,created) VALUES(?,?,?,'promote',?)",(json.dumps(asdict(old)),row[1],run,time.time()))
            self.db.commit();return new
        except BaseException:self.db.rollback();raise
    def rollback(self,expected):
        try:
            self.db.execute("BEGIN IMMEDIATE")
            old=self.active()
            if old.id!=expected:raise ValueError("stale revision")
            row=self.db.execute("SELECT old,new FROM agent_events ORDER BY seq DESC").fetchall()
            previous=next((a for a,b in row if AgentPolicy(**json.loads(b)).id==expected),None)
            if previous is None:raise ValueError("no prior revision")
            new=AgentPolicy(**json.loads(previous))
            self.db.execute("UPDATE agent_state SET spec=? WHERE id=1",(previous,))
            self.db.execute("INSERT INTO agent_events(old,new,run,action,created) VALUES(?,?,NULL,'rollback',?)",(json.dumps(asdict(old)),previous,time.time()))
            self.db.commit();return new
        except BaseException:self.db.rollback();raise
    def close(self):self.db.close()
