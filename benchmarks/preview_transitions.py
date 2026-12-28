"""Measure 1 FPS change-gated preview against controlled fixture state changes."""
from hashlib import sha256
from threading import Event
from time import monotonic,sleep,time_ns
from statistics import median
from unittest.mock import patch
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QInputDialog
from benchmarks.control import fixture
from jarvis.chat import Chat
from jarvis.windows import Controls
from jarvis.server import ROOT
import json,math

def wait_for(chat,check,seconds=5):
    t=monotonic()
    while monotonic()-t<seconds:
        chat.app.processEvents()
        if check(): return True
        sleep(.02)
    return False

def run():
    rows=[]; out=ROOT/"results"/f"preview-transitions-{time_ns()}.json"
    report={"fixture_only":True,"nominal_fps":1,"screenshots_persisted":False,"confirmations_simulated":True,"rows":rows}
    chat=Chat(auto=False)
    chat.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen);chat.show()
    try:
        with fixture("forward") as win:
            with patch("jarvis.desktop.windows",return_value=[win]),patch.object(QInputDialog,"getItem",side_effect=lambda parent,title,label,items,*_: (items[0],True)):
                chat.sharing()
            chat.share=None
            with patch.object(chat,"ask",return_value=True): chat.toggle_live_preview()
            if not wait_for(chat,lambda:chat.preview_hash is not None): raise RuntimeError("Initial frame absent")
            ui=Controls(win,lambda _:True,Event())
            for i in range(10):
                desired="On" if i%2==0 else "Off"
                before=chat.preview_hash
                controls=ui.inspect()["controles"]
                target=next(item for item in controls if item["name"]=="Mostrar legendas")
                t=monotonic()
                result=ui.change(target["id"],desired)
                verified=next(item for item in ui.inspect()["controles"] if item["name"]=="Mostrar legendas")["state"]==desired
                after=sha256(win.png()).digest()
                captured=wait_for(chat,lambda:chat.preview_hash==after and after!=before,seconds=4)
                rows.append({"step":i+1,"desired":desired,"uia_verified":verified,"new_frame":captured,
                             "same_as_direct_capture":chat.preview_hash==after,"ms":round((monotonic()-t)*1000)})
                print(i+1,desired,verified,captured,rows[-1]["ms"],flush=True)
            chat.stop_live_preview()
            report["revoked"]=not chat.preview_active and chat.preview_hash is None
    except Exception as exc: report["error"]=f"{type(exc).__name__}: {str(exc)[:200]}"
    finally:
        chat.close()
        report["complete"]=len(rows)==10
        report["passed"]=sum(r["uia_verified"] and r["new_frame"] for r in rows)
        times=sorted(r["ms"] for r in rows if r["new_frame"])
        report["p50_ms"]=median(times) if times else None
        report["p95_ms"]=times[math.ceil(.95*len(times))-1] if times else None
        with out.open("x",encoding="utf8") as f: json.dump(report,f,ensure_ascii=False,indent=2)
        print("REPORT",out.name,report["passed"],len(rows),flush=True)

if __name__=="__main__": run()
