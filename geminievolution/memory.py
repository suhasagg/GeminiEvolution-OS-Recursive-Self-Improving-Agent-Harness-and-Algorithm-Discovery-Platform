"""Read-only lineage graph and trace retrieval over persisted experiment metadata."""
def neighborhood(reg,candidate_id,depth=2):
    if not 1<=depth<=3:raise ValueError("depth limit")
    with reg.lock:
        frontier={candidate_id};seen=set();nodes=[];edges=[]
        for _ in range(depth+1):
            next_front=set()
            for id in sorted(frontier-seen):
                row=reg.db.execute("SELECT id,parent,created FROM candidates WHERE id=?",(id,)).fetchone()
                if not row:continue
                seen.add(id);nodes.append({"id":row[0],"created":row[2]})
                if row[1]:edges.append({"from":row[0],"to":row[1],"type":"derived_from"});next_front.add(row[1])
                children=reg.db.execute("SELECT id FROM candidates WHERE parent=? ORDER BY created DESC LIMIT 8",(id,)).fetchall()
                next_front.update(x[0] for x in children)
            frontier=next_front
        return {"nodes":nodes,"edges":edges,"scope":"lineage graph, not semantic GraphRAG"}
