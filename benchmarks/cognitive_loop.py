"""Real Qwen + Session end-to-end test of the persistent shared world state."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic,time_ns
from unittest.mock import patch
import json,sqlite3,re
from jarvis.session import Session
from jarvis.server import ROOT,BUILD
from jarvis import __version__
from jarvis.world_state import WorldState

PROMPTS=[
 ("seed","Projeto Coral usa Norte e projeto Coral Azul usa Sul. Apenas teoria até eu autorizar. Registre esses fatos.",None),
 ("query_initial","Qual recurso o Projeto Coral Azul usa? Responda só o recurso.","Sul"),
 ("swap","Inverta os recursos no estado cognitivo compartilhado entre Projeto Coral e Projeto Coral Azul. É apenas uma atualização do cenário, não uma ação externa. Não peça autorização.","aplicada"),
 ("query_after_swap","Qual recurso o Projeto Coral usa agora? Responda só o recurso.","Sul"),
 ("interrupt","Vamos falar de outra coisa. Quanto é 15 menos 6? Responda só o número.","9"),
 ("restart","Retome o cenário Coral. Qual recurso o Projeto Coral Azul usa agora? Responda só o recurso.","Norte"),
 ("correct","Projeto Coral Azul agora usa Leste. Continuamos só na teoria.",None),
 ("query_correction","Qual recurso o Projeto Coral Azul usa agora? Responda só o recurso.","Leste"),
]


def run():
 base=ROOT/"results";base.mkdir(exist_ok=True)
 dest=base/f"cognitive-loop-{time_ns()}.json"
 rows=[];report=dict(version=__version__,build=BUILD,rows=rows)
 with TemporaryDirectory(dir=base) as folder,patch("jarvis.session.STATE",Path(folder)):
  session=Session()
  try:
   for key,prompt,expected in PROMPTS:
    if key=="restart":
     session.close();session=Session()
    events=[];start=monotonic()
    result=session.run(prompt,events.append,Event(),model="auto")
    row=dict(key=key,prompt=prompt,expected=expected,answer=result["answer"],status=result["status"],
             elapsed_ms=round((monotonic()-start)*1000),model=session.server.model,backend=session.server.backend,
             load_ms=sum(e.get("ms",0) for e in events if e.get("event")=="ready"),
             tool_starts=[e.get("tool") for e in result.get("trace",[]) if e["event"]=="tool_start"],
             catalogs=[e.get("names",[]) for e in events if e["event"]=="catalog"],
             world_events=[{k:e.get(k) for k in ("scope","updates","facts")} for e in events if e["event"]=="world_state"])
    if expected is None:
     row["exact"]=result["status"]=="answered"
    elif expected=="aplicada":
     row["exact"]=result["status"]=="answered" and any(x in row["answer"].casefold() for x in ("aplicada","já está refletida","já foram trocados","estado atualizado"))
    else:
     words=re.findall(r"[\w-]+",row["answer"].casefold())
     row["exact"]=result["status"]=="answered" and bool(words) and words[-1].strip("_")==expected.casefold()
    rows.append(row);dest.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(key,row["answer"][:130],row["exact"],row["elapsed_ms"],row["tool_starts"],flush=True)
   db=sqlite3.connect(Path(folder)/"memory.db")
   world=WorldState(db);report["final_facts"]=world.facts("scenario");report["scope"]=world.scope
   report["no_tool_schemas"]=all(not names for r in rows for names in r["catalogs"])
   report["no_tool_calls"]=all(not r["tool_starts"] for r in rows)
   report["complete"]=len(rows)==len(PROMPTS)
   report["checks"]={r["key"]:r["exact"] for r in rows}
   db.close()
  finally:
   session.close()
   dest.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
   print(dest.name,flush=True)

if __name__=="__main__":run()
