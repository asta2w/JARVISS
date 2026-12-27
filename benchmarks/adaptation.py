"""UI Automation real em Qt descartável. Decisor de teste determinístico, sem inferência."""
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


def trial():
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
            run=Agent(Probe(),reg).run("Abrir o painel")
            trace=run["trace"]
            assert run["status"]=="answered" and len(approvals)==2,trace
            assert sum(e["event"]=="replan" for e in trace)==1
            def read():
                return {r["name"]:r for r in ui.inspect()["controles"] if r["type"]=="CheckBox"}
            controls=read()
            assert "Detalhar previsão" in controls and len(controls)==5
            assert [n for n,r in controls.items() if r["state"]=="On"]==["Painel avançado"]
            assert ui.change(controls["Painel avançado"]["id"],"Off")["verified"]
            restored=read()
            assert all(r["state"]=="Off" for r in restored.values())
            assert "Detalhar previsão" in restored["Painel avançado"]["revelou"]
            return {"verified":True,"replanned":True,"navigation_hint":True,"trace":trace}
        finally:
            if p.poll() is None: p.terminate()
            p.wait(timeout=5)


if __name__=="__main__":
    print(json.dumps(trial(),indent=2))
