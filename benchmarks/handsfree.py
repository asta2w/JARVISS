"""Áudio sintético no lugar do dispositivo. Não abre o microfone nem toca som."""
from pathlib import Path
import json
import time
from tempfile import TemporaryDirectory
from unittest.mock import patch
from PySide6.QtCore import Qt
from jarvis.companion import Companion
from jarvis.listen import SpeechGate
from jarvis.wake import Standby
from jarvis.voice import Voice
from jarvis.server import ROOT, resources
from jarvis.budget import GIB
from queue import Queue


def play_into(pcm,feed):
    gate=SpeechGate()
    data=bytes(32000)+pcm+bytes(32000)
    for i in range(0,len(data),3200):
        if gate.push(data[i:i+3200],feed): return
    raise ValueError("Pausa não detectada")


def run():
    report={"source":"SAPI pt-BR sintético / Vosk local","mic":False}
    queue=Queue()
    standby=Standby(queue)
    clips=iter([Voice().speak(text,True) for text in ("Vamos conversar sobre o projeto.","Assistente, que horas são?")])
    calls=[]
    def device(stop,seconds,automatic,feed,standby):
        calls.append(True)
        play_into(next(clips),feed)
    with patch("jarvis.wake.record",device):
        standby.run()
    event=queue.get_nowait()
    report["wake"]=event.get("request")
    assert len(calls)==2 and event.get("request")=="que horas são",report
    report["ignored_unaddressed"]=True
    print(report,flush=True)
    import sys
    if "--real" in sys.argv:
        if resources()["vram"]<=3.5*GIB: raise RuntimeError("Ensaio reservado ao perfil econômico")
        with TemporaryDirectory(dir=ROOT/"work") as tmp,patch("jarvis.session.STATE",Path(tmp)),patch("jarvis.chat.STATE",Path(tmp)):
            d=Companion(auto=False)
            d.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
            d.show()
            d.foreground_pair=None
            d.ask=lambda _:False
            d.arm=lambda:None
            def wait():
                end=time.monotonic()+100
                while d.busy or d.pending:
                    d.app.processEvents()
                    if time.monotonic()>end: raise TimeoutError()
                    time.sleep(.02)
            try:
                with patch("jarvis.companion.foreground",return_value=None),patch("jarvis.perception.foreground",return_value=None),patch.object(d,"read") as read:
                    d.warm()
                    wait()
                    assert d.session.server.backend=="cpu" and d.session.server.proc
                    d.handsfree=True
                    d.standby=standby
                    d.handle(event)
                    wait()
                    assert read.called
                    print(d.last_answer[:160],flush=True)
                    report["reply_audio_bytes"]=len(Voice().speak(d.last_answer,True))
                    report["stats"]=[json.loads(line) for line in (Path(tmp)/"diagnostico.jsonl").read_text(encoding="utf8").splitlines()]
                    print(report["stats"][-1],flush=True)
                    report["clock_ok"]=any(t["name"]=="local_time" and t["ok"] for t in report["stats"][-1]["tools"])
            finally: d.close()
    path=ROOT/"results"/f"handsfree-{time.time_ns()}.json"
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(path.name)
    if "--real" in sys.argv: assert report["clock_ok"] and report["reply_audio_bytes"]>512


if __name__=="__main__": run()
