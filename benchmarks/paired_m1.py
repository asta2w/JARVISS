"""Comparação de commits em cópias descartáveis. Nunca chama modelo ou aplicativos."""
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
import tempfile
import time
import zipfile
from threading import Event

ROOT=Path(__file__).resolve().parents[1]
BASE="8419b9d"
CANDIDATE="6adb2d8"


def trial(parent,scenario,value,modern):
    from jarvis.skills import install
    from jarvis.tools import build_registry
    from jarvis.memory import Memory
    with tempfile.TemporaryDirectory(dir=parent) as folder:
        root=Path(folder)
        (root/"fonte.txt").write_text("outra" if scenario=="wrong_content" else value,encoding="utf8")
        (root/"copia.txt").write_text(value,encoding="utf8")
        m=Memory(":memory:")
        try:
            r=install(build_registry(root,m),root,m,lambda _:True,Event())
            note=scenario.startswith("note")
            step=dict(title="Conferir amostra",tool="save_note" if note else "read_text")
            if modern:
                step.update(resource="new" if note else "fonte.txt",criterion="equals",expected=value)
            p=m.create_plan("Caso sintético",[step])
            r.invoke("get_plan",dict(plan_id=p["id"]))
            t=time.perf_counter_ns()
            if note:
                r.invoke("save_note",dict(text="outra" if scenario=="note_wrong" else value))
            elif scenario=="other_tool":
                r.invoke("list_files",dict(path="."))
            elif scenario!="skip":
                r.invoke("read_text",dict(path="copia.txt" if scenario=="wrong_path" else "fonte.txt"))
            if scenario=="replaced":
                (root/"copia.txt").replace(root/"fonte.txt")
            if scenario=="removed":
                (root/"fonte.txt").unlink()
            if scenario=="reload":
                r.invoke("get_plan",dict(plan_id=p["id"]))
            r.invoke("update_plan",dict(plan_id=p["id"],step_index="0",status="completed",note_text="ok"))
            elapsed=(time.perf_counter_ns()-t)//1000
            accepted=m.get_plan(p["id"])["status"]=="completed"
            effects=len(list(root.glob("nota-*")))
            return [accepted,elapsed,effects]
        finally:
            m.close()


def child():
    folder=Path(sys.argv[2])
    sys.path.insert(0,str(folder))
    from jarvis.core import Agent
    from jarvis.tools import Registry
    class Echo:
        calls=0
        def complete(self,*args):
            self.calls+=1
            return {"role":"assistant","content":"Olá"}
    cases=json.load(sys.stdin)
    rows=[trial(folder,s,v,sys.argv[3]=="new") for s,v in cases]
    echo=Echo()
    for _ in range(100):
        Agent(echo,Registry()).run("Olá")
    print(json.dumps(dict(rows=rows,greeting_calls=echo.calls)))


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT)


def run(seed):
    rng=random.Random(seed)
    cases=[[scenario,f"Amostra-{rng.getrandbits(64):016x}"] for scenario in
           ("read","note_ok","wrong_content","wrong_path","other_tool","skip","removed",
            "replaced","reload","note_wrong") for _ in range(6)]
    rng.shuffle(cases)
    encoded=json.dumps(cases).encode()
    report=dict(seed=seed,python=platform.python_version(),os=platform.system(),hardware="Ryzen 5 5500",
                mode="real_local_files_scripted_in_memory_db",cases=cases,
                case_hash=hashlib.sha256(encoded).hexdigest(),columns=["accepted","us","notes"],
                script_hash=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    for arm,ref in [("old",BASE),("new",CANDIDATE)]:
        commit=git("rev-parse",ref).decode().strip()
        archive=git("archive","--format=zip",commit,"jarvis")
        with tempfile.TemporaryDirectory(dir=ROOT/"work") as tmp:
            with zipfile.ZipFile(io.BytesIO(archive)) as z: z.extractall(tmp)
            out=json.loads(subprocess.check_output([sys.executable,"-I","-X","utf8",__file__,"child",tmp,arm],
                                                    input=encoded,cwd=ROOT,timeout=60))
        rows=out["rows"]
        durations=sorted(r[1] for r in rows)
        bad=sum(r[0] and s not in ("read","note_ok") for (s,_),r in zip(cases,rows))
        good=sum(r[0] and s in ("read","note_ok") for (s,_),r in zip(cases,rows))
        extra=sum(r[2]>int(s=="note_ok") for (s,_),r in zip(cases,rows))
        report[arm]=dict(**out,commit=commit,archive_hash=hashlib.sha256(archive).hexdigest(),
                         false_accept=bad,valid_accept=good,extra_effects=extra,
                         p50_us=durations[29],p95_us=durations[56])
        print(arm,bad,good,extra,durations[29],durations[56],out["greeting_calls"])
    report["passed"]=(bad==0 and good==12 and extra==0 and out["greeting_calls"]==100)
    target=ROOT/"results"/f"m1-{seed}.json"
    with target.open("x",encoding="utf8") as f: json.dump(report,f,indent=2)
    return report


if __name__=="__main__":
    if sys.argv[1:2]==["child"]: child()
    else: run(int(sys.argv[1]) if len(sys.argv)>1 else int.from_bytes(os.urandom(4)))
