"""Atomic lineage, one-shot validation leases and human-approved promotion."""
import sqlite3,json,threading,time,uuid
from contextlib import contextmanager
from .spec import Candidate
class Registry:
    def __init__(self,path):
        self.db=sqlite3.connect(path,timeout=10,check_same_thread=False)
        self.lock=threading.RLock()
        with self.db:
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("CREATE TABLE IF NOT EXISTS candidates(id TEXT PRIMARY KEY, spec TEXT NOT NULL, parent TEXT, created REAL NOT NULL)")
            self.db.execute("CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, baseline TEXT NOT NULL, candidate TEXT NOT NULL, report TEXT NOT NULL, passed INTEGER NOT NULL, created REAL NOT NULL)")
            self.db.execute("CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY AUTOINCREMENT, action TEXT NOT NULL, old TEXT, new TEXT, run TEXT, created REAL NOT NULL)")
            self.db.execute("CREATE TABLE IF NOT EXISTS state(key TEXT PRIMARY KEY,value TEXT NOT NULL)")
            self.db.execute("CREATE TABLE IF NOT EXISTS holdouts(fingerprint TEXT PRIMARY KEY, run TEXT NOT NULL)")
            self._insert(Candidate(),None)
            self.db.execute("INSERT OR IGNORE INTO state VALUES('active',?)",(Candidate().id,))
    @contextmanager
    def tx(self):
        with self.lock:
            self.db.execute("BEGIN IMMEDIATE")
            try:yield
            except BaseException:self.db.rollback();raise
            else:self.db.commit()
    def _insert(self,c,parent):
        self.db.execute("INSERT OR IGNORE INTO candidates VALUES(?,?,?,?)",(c.id,json.dumps(c.to_dict(),sort_keys=True),parent,time.time()))
    def active(self):
        with self.lock:return self.db.execute("SELECT value FROM state WHERE key='active'").fetchone()[0]
    def get(self,id):
        with self.lock:
            r=self.db.execute("SELECT spec FROM candidates WHERE id=?",(id,)).fetchone()
        if r is None:raise KeyError(id)
        return Candidate.from_dict(json.loads(r[0]))
    def lease(self,fingerprint,run):
        with self.tx():self.db.execute("INSERT INTO holdouts VALUES(?,?)",(fingerprint,run))
    def save(self,run,baseline,candidate,report,passed):
        with self.tx():
            self._insert(candidate,baseline)
            self.db.execute("INSERT INTO runs VALUES(?,?,?,?,?,?)",(run,baseline,candidate.id,json.dumps(report,allow_nan=False),int(passed),time.time()))
    def promote(self,run,expected):
        with self.tx():
            active=self.active()
            if active!=expected:raise ValueError("active revision changed")
            row=self.db.execute("SELECT baseline,candidate,passed FROM runs WHERE id=?",(run,)).fetchone()
            if not row or row[0]!=active or not row[2] or row[1]==active:raise ValueError("not an eligible passed run")
            self.db.execute("UPDATE state SET value=? WHERE key='active'",(row[1],))
            self.db.execute("INSERT INTO events(action,old,new,run,created) VALUES('promote',?,?,?,?)",(active,row[1],run,time.time()))
            return row[1]
    def rollback(self,expected):
        with self.tx():
            if self.active()!=expected:raise ValueError("active revision changed")
            row=self.db.execute("SELECT old,new FROM events WHERE action='promote' AND new=? ORDER BY seq DESC LIMIT 1",(expected,)).fetchone()
            if not row:raise ValueError("no promotion to roll back")
            self.db.execute("UPDATE state SET value=? WHERE key='active'",(row[0],))
            self.db.execute("INSERT INTO events(action,old,new,created) VALUES('rollback',?,?,?)",(expected,row[0],time.time()))
            return row[0]
    def history(self,limit=50):
        with self.lock:
            return [{"id":a,"baseline":b,"candidate":c,"passed":bool(d),"created":e} for a,b,c,d,e in self.db.execute("SELECT id,baseline,candidate,passed,created FROM runs ORDER BY created DESC LIMIT ?",(limit,))]
    def report(self,run):
        with self.lock:r=self.db.execute("SELECT report FROM runs WHERE id=?",(run,)).fetchone()
        if not r:raise KeyError(run)
        return json.loads(r[0])
    def close(self):
        with self.lock:self.db.close()
