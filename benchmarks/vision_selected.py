"""Real selected-window preview + local VLM benchmark using an isolated Qt fixture.

Only the synthetic fixture is selected; confirmations are simulated in this test.
No real user content, screenshot persistence or input automation.
"""
from pathlib import Path
from threading import Event
from time import monotonic, sleep, time_ns
from unittest.mock import patch
import json
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QInputDialog
from benchmarks.control import fixture
from jarvis.chat import Chat
from jarvis.server import Server, ROOT, BUILD
from jarvis.session import Session
from jarvis.perception import attach_sight
from jarvis.tools import Registry

def run():
    output=ROOT/"results"/f"vision-selected-{time_ns()}.json"
    report={"build":BUILD,"model_requested":"4B","fixture_only":True,"confirmations_simulated":True,
            "images_persisted":False,"rows":[]}
    chat=Chat(auto=False)
    chat.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    chat.show()
    try:
        with fixture("forward") as win:
            with patch("jarvis.desktop.windows",return_value=[win]),patch.object(
                QInputDialog,"getItem",side_effect=lambda parent,title,label,items,*_: (items[0],True)):
                chat.sharing()
            assert chat.preview_target.hwnd==win.hwnd and chat.preview_target.pid==win.pid
            chat.share=None
            started=monotonic()
            with patch.object(chat,"ask",return_value=True):
                chat.toggle_live_preview()
            while not chat.preview_changes and monotonic()-started<8:
                chat.app.processEvents()
                sleep(.02)
            if not chat.preview_changes: raise RuntimeError("Live preview produced no frame")
            report["preview_first_ms"]=round((monotonic()-started)*1000)
            assert chat.sight_target().hwnd==win.hwnd
            # Observe an unchanged fixture for one more sampling interval.
            deadline=monotonic()+1.5
            while monotonic()<deadline:
                chat.app.processEvents(); sleep(.02)
            report["preview_distinct_frames"]=chat.preview_changes
            stop=Event()
            with Server(ctx=4096,model="4B",vision=True) as server:
                engine=server.start(stop)
                report.update(model=server.model,backend=server.backend,threads=server.threads,ctx=server.ctx,
                              cache=server.cache,load_ms=server.load_ms,snapshot=server.snapshot)
                reg=Registry()
                attach_sight(reg,chat.sight_target(),stop,vision=lambda png:Session.describe_screen(engine,png,stop),fixed_scope=chat.session.selected_perception)
                t=monotonic()
                obs=reg.invoke("observe_screen",{"mode":"visual"})
                report["rows"].append({"mode":"visual","elapsed_ms":round((monotonic()-t)*1000),"result":obs})
                if obs["ok"]:
                    desc=obs["evidence"]["descricao_visual"].casefold()
                    report["recognized_expected_label"]=any(x in desc for x in ("grade","legenda","rel\u00f3gio","prefer\u00eancias"))
                else:
                    report["recognized_expected_label"]=False
                assert reg.private and reg.saw_screen
            chat.stop_live_preview()
            report["revoked"]=not chat.preview_active and chat.sight_target() is None and not chat.session.perception
            assert report["revoked"]
    except Exception as exc:
        report["error"]=f"{type(exc).__name__}: {str(exc)[:200]}"
    finally:
        chat.close()
        with output.open("x",encoding="utf-8") as f: json.dump(report,f,ensure_ascii=False,indent=2)
        print("REPORT",output.name,json.dumps(report,ensure_ascii=False),flush=True)

if __name__=="__main__":
    run()
