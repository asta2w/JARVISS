"""Ensaio determinístico de SQLite e ferramentas locais, sem chamar o modelo."""
from datetime import datetime, timezone
import json
from math import ceil
import platform
from statistics import median
from tempfile import TemporaryDirectory
from threading import Event
from time import perf_counter_ns
from pathlib import Path
from jarvis.server import ROOT, checked
from jarvis.memory import Memory
from jarvis.consolidation import suggestions, review, undo
from jarvis.procedures import record, catalog, decide, install_routines
from jarvis.tools import build_registry


def measure(fn,rounds=30):
    samples=[]
    for _ in range(rounds):
        started=perf_counter_ns()
        fn()
        samples.append(round((perf_counter_ns()-started)/1e6,4))
    return dict(ms=samples,p50_ms=round(median(samples),4),p95_ms=sorted(samples)[ceil(rounds*.95)-1])


def run():
    report=dict(kind="sqlite_and_scoped_file_io_synthetic_no_model",
                date=datetime.now(timezone.utc).isoformat(),python=platform.python_version(),
                hardware="Ryzen 5 5500 / RX 7600 / 16 GB",records=102)
    with TemporaryDirectory(dir=checked(ROOT/"work")) as tmp:
        folder=Path(tmp)
        mem=Memory(folder/"local.db")
        try:
            for i in range(100): mem.remember("semantic",f"Projeto{i} usa item{i}")
            a,b=(mem.remember("personal","Destino = "+s) for s in ("vale","serra"))
            def find():
                found=suggestions(mem)
                assert len(found)==1 and found[0][1]["id"]==a and found[0][2]["id"]==b
            report["suggestions"]=measure(find)
            merged=review(mem,suggestions(mem)[0],"Destino = praia",approved=True)
            assert len(mem.search("destino"))==1
            undo(mem,merged,approved=True)
            assert len(mem.search("destino"))==2
            scope=folder/"workspace"
            scope.mkdir()
            source=scope/"dado.txt"
            reg=build_registry(scope,mem)
            for value in ("a","b"):
                source.write_text(value,encoding="utf8")
                trace=[]
                for name,path in (("list_files","."),("read_text","dado.txt")):
                    out=reg.invoke(name,{"path":path})
                    assert out["ok"]
                    trace.append(dict(event="tool_end",tool=name,ok=out["ok"]))
                assert out["evidence"]["text"]==value
                record(mem,value,dict(trace=trace,status="answered"),["list_files","read_text"])
            row=next(catalog(mem))
            decide(mem,row["key"],"pending","active",approved=True)
            install_routines(reg,mem,Event())
            source.write_text("novo",encoding="utf8")
            name="routine_"+row["key"]
            args=dict(s1_path=".",s2_path="dado.txt")
            def use():
                result=reg.invoke(name,args)
                assert result["ok"] and result["evidence"][-1]["result"]["text"]=="novo"
            report["approved_routine"]=measure(use)
            decide(mem,row["key"],"active","disabled",approved=True)
            assert not reg.invoke(name,args)["ok"]
            report["reverted"]=True
        finally: mem.close()
    return report


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
