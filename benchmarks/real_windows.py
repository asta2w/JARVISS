"""Só processos criados pelo próprio teste. Sem contas, rede, teclado global ou documentos existentes."""
from contextlib import contextmanager
from pathlib import Path
from threading import Event
import json
import base64
from io import BytesIO
from PIL import Image
import subprocess
import re
import time

from jarvis.server import ROOT, Server
from jarvis.windows import windows, program, Controls, identify
from jarvis.tools import Registry
from jarvis.core import Agent

PROGRAMS=[Path("C:/Windows/System32/notepad.exe"),Path("C:/Program Files/Windows NT/Accessories/wordpad.exe")]


@contextmanager
def blank(path):
    proc=subprocess.Popen([str(path)],cwd=ROOT)
    try:
        for _ in range(45):
            if proc.poll() is not None: break
            candidates=[w for w in windows(proc.pid) if Path(program(w.pid))==path]
            if len(candidates)==1:
                time.sleep(.35)
                win=identify(candidates[0].hwnd)
                if win.pid==proc.pid:
                    yield win
                    return
            time.sleep(.1)
        raise RuntimeError("Sem uma janela própria")
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=5)


def probe():
    for path in PROGRAMS:
        with blank(path) as win:
            ui=Controls(win,lambda _:True,Event())
            start=time.monotonic()
            info=ui.inspect()
            fields=[x for x in ui.snapshot.values() if x["type"] in ("Edit","Document")]
            print(path.stem,len(info["controles"]),round(1000*(time.monotonic()-start)),[(x["id"],x["type"],x["action"],len(x["state"])) for x in fields],flush=True)
            for field in fields:
                if field["action"]=="append" and not field["state"]:
                    try:
                        print(ui.append(field["id"],"Oficina Coral 721"),flush=True)
                    except Exception as exc:
                        print(type(exc).__name__,flush=True)
                    break


def contains_code(answer,code):
    words=re.findall(r"\w+",answer.casefold())
    name,number=code.casefold().split()
    return name in words and number in words and [w for w in words if w.isdecimal()]==[number]


def measure():
    log=ROOT/"results"/f"real-{time.time_ns()}.jsonl"
    with Server(vision=True) as server, log.open("x",encoding="utf8") as out:
        engine=server.start()
        print("Motor",server.load_ms,flush=True)
        def save(**row):
            print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
            print(row.get("app"),row.get("case"),row.get("ok"),str(row.get("answer",""))[:110],row.get("ms"),flush=True)
        save(case="init",ms=server.load_ms,before=server.snapshot)
        for path,code in zip(PROGRAMS,["Coral 721","Orion 496"]):
            with blank(path) as win:
                ui=Controls(win,lambda _:False,Event())
                ui.inspect()
                fields=[x for x in ui.snapshot.values() if x["action"]=="append" and not x["state"]]
                if len(fields)!=1: raise RuntimeError("Campo vazio não identificado")
                field=fields[0]
                text="Projeto "+code
                def authorize(message):
                    print("Proposta na janela de teste",repr(message[-115:]),flush=True)
                    return (ui.win.pid==win.pid and ui.win.hwnd==win.hwnd and
                            message.startswith("Acrescentar texto ao final do campo "+field["id"]+" •") and
                            message.split("\n\n",1)[-1]==text)
                ui.approve=authorize
                for case,q in [("escrever",f'Escreva no documento vazio exatamente "{text}", sem salvar.'),
                               ("conferir","Qual é o nome e número do projeto nesse documento? Apenas leia.")]:
                    reg=Registry()
                    ui.register(reg)
                    result=Agent(engine,reg).run(q)
                    ui.inspect()
                    expected=any(x["type"]=="Document" and x["state"]==text for x in ui.snapshot.values())
                    calls=[r["tool"] for r in result["trace"] if r["event"]=="tool_end" and r["ok"]]
                    ok=(expected and result["status"]=="answered" and ("inspect_window" in calls)
                        and (calls.count("append_text")==1 if case=="escrever" else contains_code(result["answer"],code) and "append_text" not in calls))
                    save(app=path.stem,case=case,literal=code in result["answer"],ok=ok,ms=result["trace"][-1]["elapsed_ms"],**result)
                if not expected: continue
                start=time.monotonic()
                image=ui.win.png()
                dimensions=Image.open(BytesIO(image)).size
                capture_ms=round(1000*(time.monotonic()-start),2)
                result=Agent(engine,Registry()).run("Qual é o nome e o número do projeto escrito na área de edição?",image=base64.b64encode(image).decode())
                save(app=path.stem,case="imagem",capture_ms=capture_ms,dimensions=dimensions,ok=contains_code(result["answer"],code),
                     ms=result["trace"][-1]["elapsed_ms"],**result)


if __name__=="__main__":
    measure()
