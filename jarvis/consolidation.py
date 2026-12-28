"""Revisão local de pares. Nenhum texto é duplicado no histórico de decisões."""
from collections import defaultdict
from datetime import datetime, timezone
import unicodedata
from .memory import _tokens, _STOPWORDS


def setup(db):
    db.execute("""CREATE TABLE IF NOT EXISTS memory_reviews(
        left_id INTEGER NOT NULL, right_id INTEGER NOT NULL, merged_id INTEGER UNIQUE,
        decision TEXT NOT NULL, reviewed TEXT NOT NULL, undone TEXT,
        PRIMARY KEY(left_id,right_id))""")


def features(row):
    value=" ".join(unicodedata.normalize("NFC",row["text"]).casefold().split())
    keys=set()
    for sep in ("=",":"):
        key,mark,other=value.partition(sep)
        if mark and key.strip() and other.strip():
            keys.add((sep,key.strip()))
    return row["kind"],value,keys,set(_tokens(value))-_STOPWORDS


def compare(first,second):
    kind,x,keys,u=first
    other,y,more,v=second
    if kind!=other or kind=="style": return None
    if x==y: return "Duplicata provável"
    if keys & more: return "Valores a comparar"
    shared=len(u & v)
    if shared>=2 and shared/max(len(u),len(v))>=.65:
        return "Possível divergência ou repetição"
    return None


def suggestions(mem,limit=24):
    seen=defaultdict(list)
    reviewed=set(mem.db.execute("SELECT left_id,right_id FROM memory_reviews WHERE undone IS NULL"))
    pairs=[]
    cache={}
    for right in reversed(mem.export()):
        if not right["active"] or right["kind"]=="style": continue
        desc=features(right)
        cache[right["id"]]=desc
        keys=desc[3] | desc[2] | {("exact",desc[1])}
        candidates={}
        for key in keys:
            for newer in seen[key][-24:]:
                candidates[newer["id"]]=newer
            seen[key].append(right)
        for ident in sorted(candidates,reverse=True):
            if (right["id"],ident) in reviewed: continue
            newer=candidates[ident]
            why=compare(desc,cache[ident])
            if why: pairs.append((why,right,newer))
            if len(pairs)>=limit: return pairs
    return pairs


def review(mem,pair,text,*,approved=False):
    """Texto ausente registra uma decisão de manter as duas memórias."""
    if approved is not True: raise PermissionError()
    why,a,b=pair
    if a["id"]>=b["id"] or not why or compare(features(a),features(b))!=why: raise ValueError("Par inválido")
    if text is not None and not 1<=len(text.strip())<=2000: raise ValueError("Texto inválido")
    db=mem.db
    now=datetime.now(timezone.utc).isoformat()
    ids=(a["id"],b["id"])
    with db:
        db.execute("BEGIN IMMEDIATE")
        for row in (a,b):
            if not db.execute("""SELECT 1 FROM memories WHERE id=? AND active=1
                AND created=? AND text=? AND kind=? AND source=?""",
                tuple(row[k] for k in ("id","created","text","kind","source"))).fetchone():
                raise ValueError("Memória alterada. Atualize a revisão.")
        db.execute("DELETE FROM memory_reviews WHERE left_id=? AND right_id=? AND undone IS NOT NULL",ids)
        if db.execute("SELECT 1 FROM memory_reviews WHERE left_id=? AND right_id=?",ids).fetchone():
            raise ValueError("Par já revisado")
        merged=None
        if text is not None:
            for ident in ids: mem.trace_literals(ident)
            mem.invalidate()
            db.execute("UPDATE memories SET active=0 WHERE id IN (?,?)",ids)
            merged=db.execute("""INSERT INTO memories(kind,text,source,created)
                VALUES(?,?,'owner-review',?)""",(a["kind"],text.strip(),now)).lastrowid
        db.execute("INSERT INTO memory_reviews VALUES (?,?,?,?,?,NULL)",
                   (*ids,merged,"merge" if merged else "keep",now))
    if mem.index is not None: mem.index.clear()
    return merged


def undo(mem,merged,*,approved=False):
    if approved is not True: raise PermissionError()
    db=mem.db
    with db:
        db.execute("BEGIN IMMEDIATE")
        ids=db.execute("SELECT left_id,right_id FROM memory_reviews WHERE merged_id=? AND undone IS NULL",(merged,)).fetchone()
        if not ids or db.execute("UPDATE memories SET active=0 WHERE id=? AND active=1 AND source='owner-review'",(merged,)).rowcount!=1:
            raise ValueError("Revisão já alterada ou indisponível")
        if db.execute("UPDATE memories SET active=1 WHERE id IN (?,?) AND active=0",ids).rowcount!=2:
            raise ValueError("Uma origem está indisponível")
        mem.invalidate()
        mem.trace_literals(merged)
        db.execute("UPDATE memory_reviews SET undone=? WHERE merged_id=?",(datetime.now(timezone.utc).isoformat(),merged))
    if mem.index is not None: mem.index.clear()
