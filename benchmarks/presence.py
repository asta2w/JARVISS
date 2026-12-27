"""Voz e visão locais com janela e fala sintéticas. Nenhum acesso ao microfone."""
import json
import time
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import patch
from jarvis.listen import Recognizer, Silence
from jarvis.voice import Voice
from jarvis.perception import Sight
from jarvis.session import Session
from jarvis.server import ROOT,resources
from jarvis.budget import GIB
from .control import fixture
from jarvis.windows import Controls
from threading import Timer


def run(real=False):
    report={"mic":False,"fixture":"Qt","tts":"SAPI pt-BR","asr":"Vosk","voice":[]}
    with fixture("reverse") as win:
        # A maquete isolada não precisa de foco. A identidade é verificada pelo worker.
        read=Sight(win,Event(),focus=lambda:(win.hwnd,win.pid))
        for mode in ("controls","ocr"):
            t=time.monotonic()
            data=read.read(mode=="ocr")
            ok="legendas" in str(data).lower()
            report[mode]=dict(ok=ok,ms=round(1000*(time.monotonic()-t)))
            print(mode,ok,flush=True)
        control=Controls(win,lambda _:True,Event())
        field=next(r for r in control.inspect()["controles"] if r.get("action")=="toggle" and r["state"]=="Off")
        timer=Timer(.5,lambda:control.change(field["id"],"On"))
        timer.start()
        try: diff=read.changes()
        finally: timer.join()
        assert "agora" in diff
        report["change_ms"]=diff["intervalo_ms"]
        control.inspect()
        target=next(r for r in control.snapshot.values() if r["name"]==field["name"])
        assert control.change(target["id"],"Off")["verified"]
        rec=Recognizer()
        try:
            for text in ("Vamos conversar sobre o projeto.","Quanto espaço eu tenho no computador?","O que aparece na tela?"):
                start=time.monotonic()
                pcm=Voice().speak(text,True)
                middle=time.monotonic()
                gate=Silence()
                audio=pcm+bytes(32000)
                ended=any(gate.feed(audio[i:i+3200]) for i in range(0,len(audio),3200))
                partial=[]
                def capture(feed):
                    for i in range(0,len(audio),3200):
                        feed(audio[i:i+3200])
                result=rec.stream(capture,partial.append)
                report["voice"].append(dict(input=text,recognized=result,ended=ended,partials=len(partial),
                    tts_ms=round(1000*(middle-start)),asr_ms=round(1000*(time.monotonic()-middle))))
                print(result,ended,flush=True)
        finally: rec.close()
        if real:
            if resources()["vram"]<=3.5*GIB: raise RuntimeError("Este ensaio é de CPU")
            with TemporaryDirectory(dir=ROOT/"work") as folder,patch("jarvis.session.STATE",Path(folder)):
                s=Session(auto_vision=True)
                s.perception=True
                try:
                    stop=Event()
                    s.server.start(stop)
                    assert s.server.backend=="cpu"
                    print("CPU",s.server.load_ms,flush=True)
                    s.prime(stop)
                    from jarvis.perception import attach_sight
                    def scoped(reg,target,cancel):
                        assert target in (None,win)
                        attach_sight(reg,win,cancel)
                        reg.entries={k:v for k,v in reg.entries.items() if k in
                                     ("local_time","system_info","discover_capabilities","observe_screen")}
                    with patch("jarvis.perception.attach_sight",scoped),patch.object(Sight,"__init__",lambda self,w,c: original(self,win,c,lambda:(win.hwnd,win.pid))):
                        for text in ("Qual opção está marcada na tela? Responda apenas o nome.","Diga oi em português."):
                            start=time.monotonic()
                            output=s.run(text,lambda _:None,stop,target=win,approve=lambda _:False)
                            row=dict(answer=output["answer"][:180],tools=[e["tool"] for e in output["trace"] if e["event"]=="tool_start"],ms=round(1000*(time.monotonic()-start)))
                            report.setdefault("model",[]).append(row)
                            print(row,flush=True)
                finally: s.close()
    path=ROOT/"results"/f"presence-{time.time_ns()}.json"
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(path.name)


original=Sight.__init__
if __name__=="__main__": run("--real" in sys.argv)
