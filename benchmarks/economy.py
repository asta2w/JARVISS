"""Qwen real, CPU sob pressão de GPU, estado descartável e sem efeitos externos."""
import json
import time
from pathlib import Path
from threading import Event
from tempfile import TemporaryDirectory
from unittest.mock import patch
from statistics import median
from jarvis.session import Session
from jarvis.server import ROOT,resources
from jarvis.budget import GIB,free_ram,dedicated_bytes
from jarvis.chat import summarize


def run():
    before=resources()
    if before["vram"]<=3.5*GIB and not before["gpu_busy"]:
        raise RuntimeError("Ensaio reservado ao perfil de GPU ocupada")
    with TemporaryDirectory(dir=ROOT/"work") as tmp,patch("jarvis.session.STATE",Path(tmp)):
        s=Session(auto_vision=True)
        cancel=Event()
        try:
            srv=s.server
            srv.start(cancel)
            assert srv.backend=="cpu" and srv.threads==2 and not srv.vision
            report=dict(model=srv.model,backend=srv.backend,ctx=srv.ctx,threads=srv.threads,
                        hardware="Ryzen 5 5500 / RX 7600 / 16 GB",load_ms=srv.load_ms,
                        before=srv.snapshot,turns=[])
            print("load",srv.load_ms,flush=True)
            start=time.monotonic()
            s.prime(cancel)
            report["prime_ms"]=round(1000*(time.monotonic()-start))
            print("prime",report["prime_ms"],flush=True)
            for i,(text,expected) in enumerate([("Quanto é 12 + 8? Só o número.","20"),
                ("Quanto é 6 vezes 7? Só o número.","42"),("Qual é a capital do Brasil? Só o nome.","brasília"),
                ("Quanto é 90 menos 8? Só o número.","82"),("Quanto é 30 + 4? Só o número.","34"),
                ("Consulte a quantidade de RAM livre no sistema.","system_info")]):
                if free_ram()<3*GIB or srv.monitor.state!="ok": break
                s.history.clear()
                start=time.monotonic()
                result=s.run(text,lambda _:None,cancel,approve=lambda _:False)
                stats=summarize(result["trace"])
                elapsed=round((time.monotonic()-start)*1000)
                ok=result["status"]=="answered" and (any(t["name"]==expected and t["ok"] for t in stats["tools"])
                    if i==5 else result["answer"].casefold().strip(" .\n*")==expected and not stats["tools"])
                report["turns"].append(dict(index=i,ok=ok,total_ms=elapsed,ram=free_ram(),vram=dedicated_bytes(),**stats))
                if not ok and not stats["tools"]: print("saída sintética",repr(result["answer"][:70]),flush=True)
                print(i,ok,[t["name"] for t in stats["tools"]],elapsed,stats["first_text_ms"],stats["tokens_s"],flush=True)
                if not srv.proc: break
            samples=[t["first_text_ms"] for t in report["turns"][:5] if t["first_text_ms"] is not None]
            if samples: report.update(p50_ms=median(samples),p95_ms=max(samples))
            if srv.monitor: report["min_ram"]=min([srv.monitor.minimum or free_ram()]+[t["ram"] for t in report["turns"]])
            if len(report["turns"])==6 and free_ram()>=3*GIB and srv.monitor and srv.monitor.state=="ok":
                s.history.clear()
                report["conversation"]=[]
                for text,expected in [("A cor do objeto é violeta. Responda só OK.","ok"),
                                      ("Qual era a cor? Responda em uma palavra.","violeta")]:
                    result=s.run(text,lambda _:None,cancel,approve=lambda _:False)
                    stats=summarize(result["trace"])
                    ok=expected in result["answer"].casefold() and not stats["tools"]
                    report["conversation"].append(dict(ok=ok,**stats))
                    print("histórico",ok,stats["first_text_ms"],flush=True)
                    if not srv.monitor or srv.monitor.state!="ok": break
            path=ROOT/"results"/f"economy-{time.time_ns()}.json"
            path.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
            print(path.name)
        finally: s.close()


if __name__=="__main__": run()
