"""Teste real de descoberta, abertura e edição. Só permite uma instância nova e uma frase fictícia."""
from pathlib import Path
from threading import Event
from unittest.mock import patch
import json
import subprocess
import tempfile
import time

from .real_windows import PROGRAMS
from jarvis.session import Session
from jarvis.server import ROOT
from jarvis.windows import Controls,windows,program


def run():
    base=ROOT/"results"
    started=[]
    target=PROGRAMS[0]
    create=subprocess.Popen
    def track(args,*a,**kw):
        p=create(args,*a,**kw)
        if Path(args[0])==target:
            started.append(p)
        return p
    def limited(pid=None):
        return [w for p in started if p.poll() is None and pid in (None,p.pid) for w in windows(p.pid)]
    def approve(detail):
        if not started:
            prefix="Iniciar aplicativo sem argumentos\n"
            return detail.startswith(prefix) and Path(detail[len(prefix):])==target
        if len(started)!=1 or started[0].poll() is not None:
            return False
        if not any(w.title in detail for w in limited()):
            return False
        if detail.startswith("Ler o texto"):
            return True
        return detail.startswith("Acrescentar texto") and detail.endswith("\n\nReunião das oito")
    session=Session(auto_vision=True)
    with tempfile.TemporaryDirectory(dir=base) as tmp, patch("jarvis.session.STATE",Path(tmp)):
        try:
            session.server.start()
            with patch("jarvis.windows.windows",side_effect=limited),patch("subprocess.Popen",side_effect=track):
                prompt='Abra o Bloco de Notas e escreva exatamente "Reunião das oito". Não salve.'
                result=session.run(prompt,lambda e:None,Event(),approve=approve)
            ok=False
            if len(started)==1 and len(limited())==1:
                win=limited()[0]
                assert Path(program(win.pid))==target
                ui=Controls(win,lambda _:False,Event())
                ui.inspect()
                ok=any(f["state"]=="Reunião das oito" for f in ui.snapshot.values() if f["type"]=="Document")
            print("Efeito verificado",ok,result["answer"],[x["tool"] for x in result["trace"] if x["event"]=="tool_end"])
            (base/f"launch-{time.time_ns()}.json").write_text(json.dumps(dict(verified=ok,**result),ensure_ascii=False,indent=2),encoding="utf8")
            assert ok and result["status"]=="answered"
        finally:
            session.close()
            for proc in started:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=4)


if __name__=="__main__":
    run()
