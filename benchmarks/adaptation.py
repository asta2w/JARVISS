"""UI Automation real em Qt descartável. Decisor determinístico por padrão ou Qwen com --real."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Event
import time
from jarvis.core import Agent
from jarvis.server import ROOT, HIDDEN
from jarvis.tools import Registry
from jarvis.windows import Controls, windows


class Probe:
    def complete(self,messages,tools):
        row=json.loads(messages[-1]["content"])
        if row.get("evidence",{}).get("verified"):
            return {"role":"assistant","content":"Verificado"}
        info=row.get("nova_observacao",row)
        choices=info["controles_por_id"]["CheckBox toggle"]
        key=next(i for i,value in choices.items() if value==["Painel avançado","Off"])
        return {"role":"assistant","content":"","tool_calls":[{"id":f"call{key}","type":"function",
                "function":{"name":"change_control","arguments":json.dumps({"id":key,"desired":"On"})}}]}


def trial(engine=None):
    with TemporaryDirectory(dir=ROOT/"work") as tmp:
        directory=Path(tmp)
        p=subprocess.Popen([sys.executable,"-m","benchmarks.surface","dynamic",tmp],cwd=ROOT,creationflags=HIDDEN)
        try:
            for _ in range(70):
                matches=[win for win in windows(p.pid) if win.title.startswith("Oficina local")]
                if matches: break
                time.sleep(.1)
            win=matches[0]
            approvals=[]
            def approve(prompt):
                if p.poll() is not None or "CheckBox · Painel avançado\n" not in prompt: return False
                approvals.append(True)
                if len(approvals)==1:
                    (directory/"change").touch()
                    for _ in range(80):
                        if (directory/"ready").exists(): break
                        time.sleep(.04)
                    else: raise TimeoutError()
                return True
            ui=Controls(win,approve,Event())
            reg=Registry()
            ui.register(reg)
            run=Agent(engine or Probe(),reg,max_steps=6).run("Ative as opções avançadas e não altere mais nada.")
            trace=run["trace"]
            assert run["status"]=="answered" and len(approvals)==2,trace
            assert sum(e["event"]=="replan" for e in trace)==1
            def read():
                return {r["name"]:r for r in ui.inspect()["controles"] if r["type"]=="CheckBox"}
            controls=read()
            assert "Detalhar previsão" in controls and len(controls)==5,(controls,(directory/"observed").read_text())
            assert [n for n,r in controls.items() if r["state"]=="On"]==["Painel avançado"]
            assert ui.change(controls["Painel avançado"]["id"],"Off")["verified"]
            restored=read()
            assert all(r["state"]=="Off" for r in restored.values()),(restored,(directory/"observed").read_text())
            assert "Detalhar previsão" in restored["Painel avançado"]["revelou"]
            assert (directory/"observed").read_text().splitlines()==["1","0"],(directory/"observed").read_text()
            return {"verified":True,"replanned":True,"navigation_hint":True,"trace":trace}
        finally:
            if p.poll() is None: p.terminate()
            p.wait(timeout=5)


if __name__=="__main__":
    from datetime import datetime,timezone
    from statistics import median
    from math import ceil
    import argparse
    from jarvis.server import Server,PS
    parser=argparse.ArgumentParser()
    parser.add_argument("--real",action="store_true")
    parser.add_argument("--rounds",type=int,choices=range(1,11),default=1)
    options=parser.parse_args()
    report=dict(date=datetime.now(timezone.utc).isoformat(),kind="Qt Windows UIA",hardware="Ryzen 5 5500 / RX 7600 / 16 GB",
                decider="Qwen 4B" if options.real else "scripted probe",rounds=options.rounds)
    if options.real:
        busy=subprocess.check_output([PS,"-NoProfile","-NonInteractive","-Command",
            "if (Get-Process -Name Ride*,RobloxPlayerBeta,Cyberpunk*,JARVIS -ErrorAction SilentlyContinue) { 'busy' }"],
            creationflags=HIDDEN,timeout=10)
        if b"busy" in busy: raise SystemExit("Adiado por jogo ou assistente aberto.")
        with Server() as server:
            engine=server.start()
            report.update(load_ms=server.load_ms,ctx=server.ctx,cache=server.cache)
            runs=[trial(engine) for _ in range(options.rounds)]
    else:
        runs=[trial() for _ in range(options.rounds)]
    times=sorted(run["trace"][-1]["elapsed_ms"] for run in runs)
    report.update(runs=runs,p50_ms=median(times),p95_ms=times[ceil(len(times)*.95)-1])
    print(json.dumps(report,indent=2))
