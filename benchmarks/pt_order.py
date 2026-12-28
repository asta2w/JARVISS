"""Teste isolado de raciocínio. Modelo só recebe texto sintético, sem ferramentas."""
from hashlib import sha256
from itertools import permutations
from pathlib import Path
from threading import Event
from time import monotonic
from unittest.mock import patch
import json
import platform
import random
import re
import sys

from .intelecto import cpu_only
from jarvis.server import ROOT, Server, WEIGHTS, BUILD
from jarvis.budget import GIB,free_ram


def sample(seed):
    rng=random.Random(seed)
    for i in range(6):
        letters=sorted(rng.sample("BDFGHJKLMNPQRSTVXZ",3))
        a,b,c=rng.sample(letters,3)
        first=f"{b} vem depois de {a}" if i%2 else f"{a} antecede {b}"
        second=f"{b} vem antes de {c}" if i%2 else f"{c} sucede {b}"
        facts=[first,second]
        rng.shuffle(facts)
        yield letters,". ".join(facts)+".",a+b+c


def solve(letters,raw):
    try: edges=json.loads(raw.strip())
    except ValueError: return None
    if not isinstance(edges,list) or len(edges)!=2: return None
    if not all(isinstance(e,list) and len(e)==2 and all(v in letters for v in e)
               and e[0]!=e[1] for e in edges): return None
    valid=["".join(order) for order in permutations(letters)
           if all(order.index(a)<order.index(b) for a,b in edges)]
    return valid[0] if len(valid)==1 else None


def parse(arm,letters,raw):
    if arm=="formal": return solve(letters,raw)
    out=re.sub(r"[\s.,>*-]","",raw.upper())
    return out if sorted(out)==letters else None


def run(seed):
    path=ROOT/"results"/f"pt-order-{seed}.json"
    stop=Event()
    server=Server(model="auto",vision=False)
    report=dict(seed=seed,build=BUILD,python=platform.python_version(),hardware="Ryzen 5 5500, 16 GiB",
                script_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),rows=[],
                temperature=0,max_tokens=512,thinking=False,tools=False)
    try:
        with patch("jarvis.server.route",cpu_only):
            engine=server.start(stop)
        report.update(model=server.model,model_blob=WEIGHTS[server.model][0].name,ctx=server.ctx,
                      backend=server.backend,threads=server.threads,load_ms=server.load_ms,
                      before=server.snapshot,cache=server.cache)
        common=[dict(role="system",content="Resolva problemas de ordenação. Responda apenas no formato solicitado.")]
        tasks={"direto":"Dê a ordem das três fichas. Responda só com as três letras em sequência.",
               "formal":'Extraia apenas as duas relações. Responda em JSON [["anterior","posterior"],["anterior","posterior"]], usando uma letra por posição.'}
        report["instructions"]=[common,tasks]
        engine.prime(common+[dict(role="user",content="Olá")],[],stop)
        for i,(letters,facts,gold) in enumerate(sample(seed)):
            statement="Fichas "+", ".join(letters)+". "+facts
            for arm in list(tasks)[::1 if i%2==0 else -1]:
                if not server.monitor or server.monitor.state!="ok" or free_ram()<3*GIB:
                    report["stop"]="resources"
                    return
                messages=common+[dict(role="user",content=statement+" "+tasks[arm])]
                start=monotonic()
                times=[]
                output=engine.stream(messages,[],stop,lambda _:times.append(monotonic()))
                raw=output.get("content","")
                answer=parse(arm,letters,raw)
                ms=round(1000*(monotonic()-start))
                row=dict(case=i,statement=statement,gold=gold,arm=arm,raw=raw,parsed=answer,
                         correct=answer==gold,total_ms=ms,timings=engine.timings,
                         first_ms=round(1000*(times[0]-start)) if times else None)
                report["rows"].append(row)
                print(i,arm,row["correct"],ms,flush=True)
        report["complete"]=True
    finally:
        if server.monitor: report["min_free_ram"]=server.monitor.minimum
        server.close()
        with path.open("x",encoding="utf8") as f: json.dump(report,f,ensure_ascii=False,indent=2)


if __name__=="__main__": run(int(sys.argv[1]))
