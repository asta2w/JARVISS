import time
import sys
import subprocess
import threading
import json
from contextlib import contextmanager
from jarvis.server import Server, ROOT, HIDDEN
from jarvis.windows import windows,Controls
from jarvis.core import Agent
from jarvis.tools import Registry


@contextmanager
def fixture(order):
    p=subprocess.Popen([sys.executable, "-m", "benchmarks.surface",order],creationflags=HIDDEN,cwd=ROOT)
    try:
        for _ in range(40):
            visible=[x for x in windows(p.pid) if x.title.startswith("Oficina local")]
            if visible:
                yield visible[0]
                return
            time.sleep(.1)
        raise RuntimeError("Janela de teste ausente")
    finally:
        p.terminate()
        p.wait(timeout=4)


def run():
    all_ok=True
    with Server() as server, (ROOT/"results"/f"control-{time.time_ns()}.jsonl").open("x",encoding="utf8") as log:
        engine=server.start()
        for order in ("forward","reverse"):
            with fixture(order) as win:
                registry=Registry()
                ui=Controls(win,lambda detail:True,threading.Event())
                ui.register(registry)
                for index,prompt in enumerate(["Ative as legendas na janela compartilhada.", "Quero tirar a grade dessa tela.", "Já está mostrando as legendas? Só confira."]):
                    result=Agent(engine,registry).run(prompt)
                    observed=ui.inspect()["controles"]
                    states={row["name"]:row["state"] for row in observed if row.get("action")=="toggle"}
                    calls=[ev["tool"] for ev in result["trace"] if ev["event"]=="tool_end" and ev["ok"]]
                    passed=(result["status"]=="answered" and "inspect_window" in calls
                            and calls.count("change_control")==int(index<2) and
                            states=={"Exibir grade":"On" if index==0 else "Off",
                                     "Mostrar legendas":"On","Sincronizar relógio":"Off"})
                    all_ok=all_ok and passed
                    print(order,passed,calls,result["answer"],flush=True)
                    print(json.dumps(dict(order=order,passed=passed,prompt=prompt,observed=observed,**result),ensure_ascii=False),file=log,flush=True)
    assert all_ok, "Falha nos controles"


if __name__=="__main__":
    run()
