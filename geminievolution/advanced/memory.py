"""Bounded semantic research memory with provenance and reviewed skill records."""
import sqlite3,json,math,hashlib,time,re
class ResearchMemory:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS notes(id TEXT PRIMARY KEY, text TEXT NOT NULL, source TEXT NOT NULL, vector TEXT, created REAL)")
            self.db.execute("CREATE TABLE IF NOT EXISTS links(src TEXT,dst TEXT,kind TEXT,PRIMARY KEY(src,dst,kind))")
            self.db.execute("CREATE TABLE IF NOT EXISTS skills(id TEXT PRIMARY KEY,spec TEXT NOT NULL,evidence TEXT NOT NULL,approved INTEGER DEFAULT 0)")
    def put(self,text,source,vector=None):
        if not isinstance(text,str) or not 1<=len(text)<=8192 or not isinstance(source,str) or not 1<=len(source)<=1024:raise ValueError("invalid note")
        if vector is not None and (not 1<=len(vector)<=4096 or any(not isinstance(v,(float,int)) or not math.isfinite(v) for v in vector)):raise ValueError("invalid embedding")
        id=hashlib.sha256(json.dumps([text,source]).encode()).hexdigest()
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO notes VALUES(?,?,?,?,?)",(id,text,source,json.dumps(vector) if vector is not None else None,time.time()))
        return id
    def link(self,a,b,kind):
        if kind not in ("derived_from","supports","contradicts"):raise ValueError("invalid relation")
        if any(not self.db.execute("SELECT 1 FROM notes WHERE id=?",(x,)).fetchone() for x in (a,b)):raise ValueError("missing note")
        with self.db:self.db.execute("INSERT OR IGNORE INTO links VALUES(?,?,?)",(a,b,kind))
    def retrieve(self,question,vector=None,k=5):
        if not 1<=k<=10 or not isinstance(question,str) or len(question)>8192:raise ValueError("invalid retrieval")
        q=set(re.findall(r"\w+",question.casefold()))
        rows=self.db.execute("SELECT id,text,source,vector FROM notes ORDER BY created DESC LIMIT 2048").fetchall()
        def sim(a,b):
            if a is None or b is None or len(a)!=len(b):return 0.
            d=math.sqrt(sum(x*x for x in a)*sum(y*y for y in b))
            return sum(x*y for x,y in zip(a,b))/d if d else 0.
        scored=[]
        for id,text,source,raw in rows:
            lex=len(q&set(re.findall(r"\w+",text.casefold())))/max(1,len(q))
            semantic=sim(vector,json.loads(raw) if raw else None)
            scored.append((lex+semantic,id,text,source))
        top=sorted(scored,key=lambda x:(-x[0],x[1]))[:k];ids={r[1] for r in top}
        for id in tuple(ids):
            for a,b in self.db.execute("SELECT src,dst FROM links WHERE src=? OR dst=? LIMIT 8",(id,id)):
                ids.update((a,b))
        result=[]
        for id in sorted(ids)[:40]:
            row=self.db.execute("SELECT text,source FROM notes WHERE id=?",(id,)).fetchone()
            if row:result.append({"id":id,"text":row[0],"source":row[1]})
        return result
    def propose_skill(self,policy,evidence_ids):
        # Fixed skill schema, no executable text; explicit operator approval.
        from ..spec import Candidate
        c=Candidate.from_dict(policy)
        if not 1<=len(evidence_ids)<=16 or any(not self.db.execute("SELECT 1 FROM notes WHERE id=?",(x,)).fetchone() for x in evidence_ids):raise ValueError("missing evidence")
        with self.db:self.db.execute("INSERT OR IGNORE INTO skills VALUES(?,?,?,0)",(c.id,json.dumps(c.to_dict()),json.dumps(evidence_ids)))
        return c.id
    def approve(self,id):
        with self.db:
            r=self.db.execute("UPDATE skills SET approved=1 WHERE id=?",(id,))
            if not r.rowcount:raise KeyError(id)
    def skill(self,id):
        from ..spec import Candidate
        row=self.db.execute("SELECT spec FROM skills WHERE id=? AND approved=1",(id,)).fetchone()
        if not row:raise ValueError("unapproved skill")
        return Candidate.from_dict(json.loads(row[0]))
    def close(self):self.db.close()

def embed_gemini(client,model,texts):
    if not 1<=len(texts)<=16 or any(not isinstance(t,str) or len(t)>8192 for t in texts):raise ValueError("embedding budget")
    r=client.models.embed_content(model=model,contents=texts)
    return [list(e.values) for e in r.embeddings]
