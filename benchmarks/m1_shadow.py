"""Mesmo fluxo real de ferramentas, observador sem poder de veto, banco descartável."""
from threading import Event
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from jarvis.evidence import Evidence
from jarvis.memory import Memory
from jarvis.server import ROOT
from jarvis.skills import install
from jarvis.tools import build_registry
from benchmarks.cognitive_audit import run as audit


def run():
    results = []
    with TemporaryDirectory(dir=ROOT/"work") as temp:
        root = Path(temp)
        (root/"item.txt").write_text("amostra", encoding="utf8")
        for label, ops in [
            ("note_only", []), ("catalog", ["discover_capabilities"]),
            ("read", ["read_text"]), ("failed", ["missing"]),
            ("read_then_failure", ["read_text","missing"]),
            ("reloaded", ["read_text","get_plan"]),
            ("effect", ["save_note"])
        ]:
            mem = Memory(":memory:")
            try:
                reg = install(build_registry(root,mem),root,mem,lambda _:True,Event())
                plan = mem.create_plan("Ensaio",["Registrar nota" if label=="effect" else "Ler item"])
                obs = Evidence()
                args = {"get_plan":{"plan_id":plan["id"]}, "discover_capabilities":{"query":"ler"},
                        "read_text":{"path":"item.txt"}, "missing":{"path":"ausente.txt"},
                        "save_note":{"text":"amostra"}}
                for op in ["get_plan",*ops]:
                    name = "read_text" if op=="missing" else op
                    out = reg.invoke(name,args[op])
                    if out["ok"] != (op!="missing"):
                        raise RuntimeError(op)
                    obs.observe(reg.plan,name,out)
                would = obs.receipt(reg.plan,0) is not None
                actual = reg.invoke("update_plan",dict(plan_id=plan["id"],step_index="0",
                                    status="completed",note_text="Pronto"))["ok"]
                results.append(dict(case=label, accepted=actual, observer=would, **obs.summary()))
            finally:
                mem.close()
    probes = audit()
    return {"mode":"scripted_local", "steps":results,
            "unsupported":probes["unsupported_claim"], "revocation":probes["revocation"]}


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
