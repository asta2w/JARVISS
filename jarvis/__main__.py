import argparse
import json
from threading import Event
from .session import Session, storage
from .server import STATE, checked
from . import __version__


def main():
    p = argparse.ArgumentParser(description="JARVIS local")
    p.add_argument("--version",action="version",version=__version__)
    group = p.add_mutually_exclusive_group()
    group.add_argument("--remember",nargs=2,metavar=("TIPO","TEXTO"))
    group.add_argument("--forget",type=int)
    group.add_argument("--export-memory",action="store_true")
    group.add_argument("--once")
    group.add_argument("--gui", action="store_true")
    group.add_argument("--chat", action="store_true")
    p.add_argument("--supersedes",type=int)
    p.add_argument("--panel",action="store_true",help="Permitir somente o painel do JARVIS nesta sessão CLI")
    a=p.parse_args()
    if a.remember or a.forget is not None or a.export_memory:
        with storage() as mem:
            if a.remember:
                print("Memória",mem.remember(*a.remember,supersedes=a.supersedes))
            elif a.forget is not None:
                print("Removidas",mem.forget(a.forget))
            else:
                print(json.dumps(mem.export(),ensure_ascii=False,indent=2))
        return
    import msvcrt
    checked(STATE).mkdir(exist_ok=True)
    with checked(STATE/"session.lock").open("a+b") as lock:
        try:
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            if a.gui or a.chat:
                import ctypes
                ctypes.windll.user32.MessageBoxW(None,"Já há uma sessão do JARVIS em execução. Encerre a sessão anterior para abrir esta versão.","JARVIS",64)
                return
            p.error("JARVIS já está em execução.")
        with storage() as mem:
            interrupted=mem.recover()
        if a.chat:
            from .chat import Chat
            Chat(interrupted).run()
            return
        if a.gui:
            from .companion import Companion
            Companion(interrupted).run()
            return
        if interrupted:
            print("Sessão anterior interrompida. Nenhuma ação será repetida.")
        session=Session()
        def event(e):
            if e["event"]=="delta":
                print(e["text"],end="",flush=True)
            elif e["event"]=="tool_end":
                print("\n",e["tool"],"✓" if e["ok"] else "falhou",flush=True)
            elif e["event"]=="loading":
                print("Carregando o Qwen local…",flush=True)
        try:
            while True:
                try:
                    text=a.once if a.once is not None else input("\nVocê > ").strip()
                    if not text:
                        if a.once is not None: p.error("Entrada vazia")
                        continue
                    result=session.run(text,event,Event(),a.panel)
                    print()
                    if result["status"]!="answered":
                        print(result["answer"])
                        if a.once is not None: raise SystemExit(1)
                    if a.once is not None: break
                except (KeyboardInterrupt,EOFError):
                    break
                except (RuntimeError,ValueError,OSError) as error:
                    print(error)
                    if a.once is not None: raise SystemExit(1)
        finally:
            session.close()


if __name__=="__main__":
    main()
