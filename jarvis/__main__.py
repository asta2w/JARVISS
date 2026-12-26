import argparse
import json
from pathlib import Path
from .core import Agent
from .engine import LocalEngine
from .memory import Memory
from .tools import build_registry

def main():
    p=argparse.ArgumentParser(description="JARVIS local — protótipo B")
    p.add_argument("--url",default="http://127.0.0.1:8080")
    p.add_argument("--model",default="local")
    p.add_argument("--state",type=Path,default=Path("state"))
    p.add_argument("--workspace",type=Path)
    p.add_argument("--apps",type=Path,help="JSON explícito de apps autorizados; sem opção, não abre apps.")
    p.add_argument("--remember",nargs=2,metavar=("TIPO","TEXTO"))
    p.add_argument("--supersedes",type=int)
    p.add_argument("--forget",type=int)
    p.add_argument("--export-memory",action="store_true")
    p.add_argument("--once")
    a=p.parse_args()
    a.state.mkdir(parents=True,exist_ok=True)
    m=Memory(a.state/"memory.db")
    try:
        if a.remember: print("Memória:",m.remember(*a.remember,supersedes=a.supersedes)); return
        if a.forget is not None: print("Removidas:",m.forget(a.forget)); return
        if a.export_memory: print(json.dumps(m.export(),ensure_ascii=False,indent=2)); return
        w=a.workspace or a.state/"workspace"
        w.mkdir(parents=True,exist_ok=True)
        apps=json.loads(a.apps.read_text(encoding="utf-8")) if a.apps else None
        agent=Agent(LocalEngine(a.url,a.model),build_registry(w,m,apps))
        def event(e):
            if e["event"] in ("tool_start","tool_end","finished"):
                print("[evento]",json.dumps(e,ensure_ascii=False),flush=True)
        def run(q): print(agent.run(q,event)["answer"],flush=True)
        if a.once: run(a.once); return
        while True:
            try: q=input("\nVocê: ").strip()
            except (EOFError,KeyboardInterrupt): break
            if q:
                try: run(q)
                except KeyboardInterrupt: print("\nInterrompido.")
    finally: m.close()
if __name__=="__main__": main()
