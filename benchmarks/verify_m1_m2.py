"""Confere evidências já salvas sem chamar modelos, microfone ou interfaces."""
from pathlib import Path
import hashlib
import json
import statistics

from .m2_trials import run
from .pt_order import parse

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/"evidence"/"benchmarks"


def read(name):
    return json.loads((BASE/(name+".json")).read_text(encoding="utf8"))


def check(ok,message):
    if not ok: raise ValueError(message)


def verify():
    manifest=read("m1-m2-manifest")
    for name,digest in manifest["artifacts"].items():
        check(hashlib.sha256((BASE/name).read_bytes().replace(b"\r\n",b"\n")).hexdigest()==digest,name)
    pair=read("m1-paired")
    check(hashlib.sha256(json.dumps(pair["cases"]).encode()).hexdigest()==pair["case_hash"],"casos")
    for arm in ("old","new"):
        rows=pair[arm]["rows"]
        check(len(rows)==len(pair["cases"])==60 and pair[arm]["greeting_calls"]==100,arm)
        positive=negative=extra=0
        for (label,_),(ok,us,notes) in zip(pair["cases"],rows):
            if label in ("read","note_ok"): positive+=ok
            else: negative+=ok
            extra+=notes>int(label=="note_ok")
        check((positive,negative,extra)==((12,30,6) if arm=="old" else (12,0,0)),arm)
    reference=read("world-heldout")
    replay=json.loads(json.dumps(run(reference["seed"])))
    check(replay["causal"]==reference["causal"],"causal")
    check(len(replay["worlds"])==len(reference["worlds"])==60,"worlds")
    for new,old in zip(replay["worlds"],reference["worlds"]):
        for k in ("edges","changed","gold","suffix_extra"):
            check(new[k]==old[k],k)
        for k in ("flat","indexed"):
            check(new[k]["exact"] and old[k]["exact"],k)
    pt=read("pt-order-324739")
    check(pt["complete"] and len(pt["rows"])==12,"Qwen")
    for arm in ("direto","formal"):
        rows=[r for r in pt["rows"] if r["arm"]==arm]
        for r in rows:
            answer=parse(arm,sorted(r["gold"]),r["raw"])
            check(answer==r["parsed"] and (answer==r["gold"])==r["correct"],arm)
        print(arm,sum(r["correct"] for r in rows),statistics.median(r["total_ms"] for r in rows))
    print("Verificação concluída")


if __name__=="__main__": verify()
