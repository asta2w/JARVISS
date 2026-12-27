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


def reason(a,b):
    if a["kind"]!=b["kind"] or a["kind"]=="style": return None
    def normalize(text):
        return " ".join(unicodedata.normalize("NFC",text).casefold().split())
    x,y=map(normalize,(a["text"],b["text"]))
    if x==y: return "Duplicata provável"
    for sep in ("=",":"):
        key,mark,value=x.partition(sep)
        other,_,second=y.partition(sep)
        if mark and key.strip() and key.strip()==other.strip() and value.strip() and second.strip():
            return "Valores a comparar"
    u,v=(set(_tokens(t))-_STOPWORDS for t in (x,y))
    shared=len(u & v)
    if shared>=2 and shared/max(len(u),len(v))>=.65:
        return "Possível divergência ou repetição"
    return None


def suggestions(mem,limit=24):
    seen=defaultdict(list)
    reviewed=set(mem.db.execute("SELECT left_id,right_id FROM memory_reviews WHERE undone IS NULL"))
    pairs=[]
    for right in reversed(mem.export()):
        if not right["active"] or right["kind"]=="style": continue
        keys=set(_tokens(right["text"]))-_STOPWORDS
        keys.add(("exact"," ".join(right["text"].casefold().split())))
        for sep in ("=",":"):
            if sep in right["text"]: keys.add((sep,right["text"].split(sep,1)[0].strip().casefold()))
        candidates={}
        for key in keys:
            for newer in seen[key][-24:]:
                candidates[newer["id"]]=newer
            seen[key].append(right)
        for ident in sorted(candidates,reverse=True):
            if (right["id"],ident) in reviewed: continue
            newer=candidates[ident]
            why=reason(right,newer)
            if why: pairs.append((why,right,newer))
            if len(pairs)>=limit: return pairs
    return pairs


def review(mem,pair,text,*,approved=False):
    """Texto ausente registra uma decisão de manter as duas memórias."""
    if approved is not True: raise PermissionError()
    why,a,b=pair
    if a["id"]>=b["id"] or not why or reason(a,b)!=why: raise ValueError("Par inválido")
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
        db.execute("UPDATE memory_reviews SET undone=? WHERE merged_id=?",(datetime.now(timezone.utc).isoformat(),merged))
    if mem.index is not None: mem.index.clear()
