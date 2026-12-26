"""Exercita a barra com a fila real, sem compartilhar a área de trabalho nem usar o microfone."""
import json
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch

from PySide6.QtCore import Qt,QTimer
from jarvis.desktop import Desktop
from jarvis.server import ROOT,checked


def run():
    base=checked(ROOT/"results")
    base.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base) as temp, patch("jarvis.session.STATE",Path(temp)), \
         patch("jarvis.windows.Apps.discover",return_value=[{"app":"correio","aberto":False},{"app":"observatorio","aberto":True}]):
        w=Path(temp)/"workspace"
        w.mkdir()
        (w/"oficina.txt").write_text("Dois motores. Cor do primeiro motor: violeta.",encoding="utf8")
        d=Desktop()
        d.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        d.show()
        d.ask=lambda text:False
        data=[]
        def wait():
            limit=time.monotonic()+105
            while d.busy or d.pending:
                d.app.processEvents()
                time.sleep(.02)
                if time.monotonic()>limit:
                    d.stop()
                    raise TimeoutError()
        def event(e):
            if e["event"]=="result":
                data.append(dict(status=e["status"],answer=e["answer"],trace=e.get("trace",[])))
                print(e["status"],e["answer"][:180],flush=True)
            handle(e)
        handle=d.handle
        d.handle=event
        def send(text):
            d.entry.setText(text)
            d.entry.returnPressed.emit()
        try:
            d.grab().save(str(base/"bar.png"))
            send("Oi! Hoje vou chamar meu projeto de Vento.")
            send("Que nome eu escolhi para o projeto?")
            wait()
            send("Olha na pasta e me diz qual a cor do primeiro motor.")
            wait()
            d.grab().save(str(base/"conversa.png"))
            send("Consulte os documentos do Skydive sobre a lentidão do Qwen e cite uma fonte.")
            wait()
            send("Quais aplicativos você encontrou? Só liste.")
            wait()
            send("Crie uma nota com o texto Pista Azul.")
            wait()
            assert list(w.iterdir())==[w/"oficina.txt"]
            d.clear()
            d.pause()
            assert d.paused and not d.session.server.proc
            d.pause()
            assert not d.paused
            send("Escreva um conto.")
            QTimer.singleShot(600,d.stop)
            wait()
            assert not d.session.server.proc
            assert len(data)==7 and data[0]["status"]=="answered" and "vento" in data[1]["answer"].casefold()
            assert "violeta" in data[2]["answer"].casefold()
            assert "relatório" in data[3]["answer"].casefold()
            assert "correio" in data[4]["answer"].casefold()
            assert data[5]["status"]=="denied" and data[6]["status"]=="cancelled"
        finally:
            d.close()
            (base/f"desktop-{time.time_ns()}.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")


if __name__=="__main__":
    run()
