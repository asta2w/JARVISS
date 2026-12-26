"""Percorre a interface completa com Qwen e dois programas locais isolados."""
import json
from pathlib import Path
import tempfile
import time
from unittest.mock import patch
from PySide6.QtCore import Qt
from jarvis.server import ROOT
from jarvis.chat import Chat
from jarvis.windows import Controls,windows,identify
from threading import Event
from .real_windows import blank, PROGRAMS


def run():
    out=ROOT/"results"
    with tempfile.TemporaryDirectory(dir=out) as tmp, patch("jarvis.session.STATE",Path(tmp)), patch("jarvis.chat.STATE",Path(tmp)):
        d=Chat(auto=False)
        d.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        d.show()
        d.app.processEvents()
        def wait():
            deadline=time.monotonic()+90
            while d.busy or d.pending:
                d.app.processEvents()
                time.sleep(.01)
                if time.monotonic()>deadline:
                    d.stop()
                    raise TimeoutError()
        path=out/f"chat-{time.time_ns()}.jsonl"
        def send(prompt):
            d.entry.setText(prompt)
            d.submit()
            wait()
            stats=json.loads((Path(tmp)/"diagnostico.jsonl").read_text(encoding="utf8").splitlines()[-1])
            print(stats["status"],stats["total_ms"],[t["name"] for t in stats["tools"]],d.last_answer[:145],flush=True)
            with path.open("a",encoding="utf8") as file:
                print(json.dumps(dict(prompt=prompt,answer=d.last_answer,**stats),ensure_ascii=False),file=file)
            return stats
        try:
            d.warm()
            wait()
            assert d.session.server.vision
            print("Startup",d.session.server.load_ms,flush=True)
            d.ask=lambda text:False
            send("Diga em uma frase o que é um eclipse solar.")
            send("Quanto é 17 vezes 6?")
            d.grab().save(str(out/"chat.png"))
            with blank(PROGRAMS[0]) as win:
                def limited(pid=None):
                    return windows(win.pid) if pid in (None,win.pid) else []
                def approve(detail):
                    return ((detail.startswith("Ler o texto") and win.title in detail) or
                        (detail.startswith("Acrescentar texto") and win.title in detail and
                         detail.split("\n\n",1)[-1]=="Revisar o motor"))
                d.ask=approve
                d.session.history.clear()
                with patch("jarvis.windows.windows",side_effect=limited),patch("jarvis.windows.applications",return_value={}):
                    stats=send('Encontre o aplicativo notepad aberto, leia a janela e acrescente exatamente "Revisar o motor" no documento. Não salve.')
                updated=identify(win.hwnd)
                assert updated.pid==win.pid
                ui=Controls(updated,lambda _:False,Event())
                ui.inspect()
                ok=any(x["type"]=="Document" and x["state"]=="Revisar o motor" for x in ui.snapshot.values())
                print("Efeito confirmado",ok,flush=True)
                d.grab().save(str(out/"autonomia.png"))
            with blank(PROGRAMS[1]) as win:
                d.session.history.clear()
                ui=Controls(win,lambda msg:msg.endswith("\n\nFicha Azul 831"),Event())
                ui.inspect()
                field=next(x for x in ui.snapshot.values() if x["action"]=="append" and x["state"]=="")
                ui.append(field["id"],"Ficha Azul 831")
                d.share=(ui.win,ui.win.png(),True)
                mixed=send("Consulte o texto dessa janela e informe o número da ficha e o programa aberto.")
                print("Misto", "831" in d.last_answer and "wordpad" in d.last_answer.lower(),flush=True)
                d.grab().save(str(out/"misto.png"))
            print("Motor reutilizado",d.session.server.load_ms,flush=True)
        finally:
            d.close()


if __name__=="__main__":
    run()
