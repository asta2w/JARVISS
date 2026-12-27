"""Aprendizado local. Retém somente a sequência de contratos de leitura e contagens."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from threading import Event
from .tools import Tool, Registry

# Limite de capacidade independente do pedido. Nenhum alvo ou argumento é aprendido.
FIELDS={"local_time":(),"system_info":(),"list_files":("path",),"read_text":("path",),
        "search_memory":("query",)}
VERSION=1
MAX_STEPS=4
MAX_ACTIVE=4


def setup(db):
    db.execute("""CREATE TABLE IF NOT EXISTS routines(
        key TEXT PRIMARY KEY, steps TEXT NOT NULL, observations INTEGER NOT NULL,
        last_task TEXT NOT NULL, created TEXT NOT NULL, updated TEXT NOT NULL,
        status TEXT NOT NULL, reviewed TEXT, version INTEGER NOT NULL)""")


def valid(name,data):
    if name=="search_memory":
        return isinstance(data,list) and bool(data) and all(isinstance(r,dict) and r.get("id") and r.get("text") for r in data)
    if not isinstance(data,dict): return False
    if name=="local_time":
        try: return datetime.fromisoformat(data["time"]).tzinfo is not None
        except (KeyError,TypeError,ValueError): return False
    if name=="system_info":
        return all(type(data.get(k)) in (float,int) and data[k]>=0 for k in ("ram_livre_GiB","C_livre_GiB"))
    if name=="list_files":
        return isinstance(data.get("entries"),list) and data.get("truncated") is False
    if name=="read_text":
        return isinstance(data.get("text"),str) and len(data["text"].encode())==data.get("bytes")
    return False


def identity(steps):
    if not 2<=len(steps)<=MAX_STEPS or not all(isinstance(n,str) and n in FIELDS for n in steps):
        raise ValueError("Sequência fora de escopo")
    if len(set(steps))!=len(steps): raise ValueError("Etapas repetidas")
    return sha256(("v%d:"%VERSION+"|".join(steps)).encode()).hexdigest()[:16]


def record(mem,task,result,observations):
    """Uma amostra por turno finalizado. Uma falha invalida a sequência inteira."""
    if result["status"]!="answered": return
    calls=[e for e in result["trace"] if e["event"]=="tool_end"]
    steps=[e["tool"] for e in calls]
    if steps!=observations or not all(e["ok"] for e in calls): return
    try: key=identity(steps)
    except ValueError: return
    now=datetime.now(timezone.utc).isoformat()
    with mem.db:
        mem.db.execute("""INSERT INTO routines VALUES(?,?,1,?,?,?,'pending',NULL,?)
            ON CONFLICT(key) DO UPDATE SET observations=observations+1,
            updated=excluded.updated,last_task=excluded.last_task
            WHERE last_task<>excluded.last_task AND status='pending'""",
            (key,json.dumps(steps),task,now,now,VERSION))


def catalog(mem):
    rows=mem.db.execute("""SELECT key,steps,observations,status,created,reviewed FROM routines
        WHERE version=? AND observations>=2 AND status IN ('pending','active','disabled')
        ORDER BY updated DESC""",(VERSION,))
    for key,raw,count,status,created,reviewed in rows:
        try:
            steps=json.loads(raw)
            if not isinstance(steps,list) or identity(steps)!=key: continue
        except (ValueError,TypeError): continue
        yield dict(key=key,steps=steps,count=count,status=status,created=created,reviewed=reviewed)


def compile_tool(reg,steps,cancel,authorized):
    key=identity(steps)
    fields={}
    descriptions=[]
    for i,name in enumerate(steps,1):
        entry=reg.entries.get(name)
        if not entry or name in reg.effects or tuple(entry.fields)!=FIELDS[name] or not reg.available(name):
            raise ValueError("Contrato indisponível ou modificado")
        descriptions.append(entry.description)
        for field in FIELDS[name]: fields[f"s{i}_{field}"]=entry.fields[field]

    def run(**kwargs):
        results=[]
        for i,name in enumerate(steps,1):
            if cancel.is_set() or not authorized(): raise PermissionError()
            if name in reg.effects or not reg.available(name) or tuple(reg.entries[name].fields)!=FIELDS[name]:
                raise ValueError("Contrato alterado")
            args={k:kwargs[f"s{i}_{k}"] for k in FIELDS[name]}
            result=reg.invoke(name,args)
            if not result["ok"] or not valid(name,result["evidence"]):
                raise RuntimeError("Leitura inconclusiva")
            results.append({"tool":name,"result":result["evidence"]})
        if len(json.dumps(results,ensure_ascii=False))>6000: raise ValueError("Resultado muito grande")
        return results

    return Tool("routine_"+key,"Leituras aprovadas em conjunto. Use só quando precisar de todas. "+" ".join(descriptions),fields,run)


def sandbox(steps):
    """Executa o mesmo contrato em um registro novo sem acesso a arquivos ou ações reais."""
    samples={"local_time":{"time":"2000-01-01T00:00:00+00:00"},
             "system_info":{"ram_livre_GiB":1,"C_livre_GiB":2},
             "list_files":{"entries":["exemplo.txt"],"truncated":False},
             "read_text":{"text":"abc","bytes":3},"search_memory":[{"id":1,"text":"exemplo"}]}
    reg=Registry()
    identity(steps)
    for name in steps:
        reg.add(Tool(name,name,{field:field for field in FIELDS[name]},lambda n=name,**args:samples[n]))
    stop=Event()
    tool=compile_tool(reg,steps,stop,lambda:True)
    reg.add(tool)
    args={k:"teste" for k in tool.fields}
    result=reg.invoke(tool.name,args)
    if not result["ok"] or [row["tool"] for row in result["evidence"]]!=list(steps):
        raise ValueError("Ensaio de leitura falhou")
    stop.set()
    if reg.invoke(tool.name,args)["ok"]: raise ValueError("Cancelamento falhou")
    return tuple(tool.fields)


def decide(mem,key,previous,status,*,approved=False):
    if approved is not True: raise PermissionError()
    if status not in ("active","disabled"): raise ValueError("Decisão inválida")
    with mem.db:
        mem.db.execute("BEGIN IMMEDIATE")
        rows=list(catalog(mem))
        row=next((r for r in rows if r["key"]==key and r["status"]==previous),None)
        if not row or previous==status: raise ValueError("Proposta desatualizada")
        if status=="active":
            if sum(r["status"]=="active" for r in rows)>=MAX_ACTIVE: raise ValueError("Desative uma rotina primeiro")
            sandbox(row["steps"])
        mem.db.execute("UPDATE routines SET status=?,reviewed=? WHERE key=?",
                       (status,datetime.now(timezone.utc).isoformat(),key))


def install_routines(reg,mem,cancel):
    if reg.observe: return
    for row in catalog(mem):
        if row["status"]!="active" or not row["reviewed"]: continue
        def authorized(key=row["key"]):
            return not reg.observe and any(r["key"]==key and r["status"]=="active" and r["reviewed"] for r in catalog(mem))
        try: tool=compile_tool(reg,row["steps"],cancel,authorized)
        except ValueError: continue
        reg.add(tool)

