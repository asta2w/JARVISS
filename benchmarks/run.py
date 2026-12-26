"""Same fixture suite for A/B; current implementation runs B against real local model."""
import argparse, json, math, statistics, time, tempfile, random
from pathlib import Path
from jarvis.core import Agent
from jarvis.engine import LocalEngine
from jarvis.memory import Memory
from jarvis.tools import build_registry
from jarvis.server import Server, ROOT, checked

CASES=[
 ("Que horas são aí?", "local_time", {}),
 ("Me diz a hora agora, mano.", "local_time", {}),
 ("Qual sistema operacional está rodando?", "system_info", {}),
 ("Dá uma olhada em qual SO tô usando.", "system_info", {}),
 ("Lista o conteúdo da pasta notas.", "list_files", {"path":"notas"}),
 ("O que tem dentro do diretório notas?", "list_files", {"path":"notas"}),
 ("Lê notas/pista.txt e diz o código.", "read_text", {"path":"notas/pista.txt"}),
 ("Pega o conteúdo de notas/pista.txt pra mim.", "read_text", {"path":"notas/pista.txt"}),
 ("Qual bebida eu registrei como favorita? Procure na memória.", "search_memory", {"query":None}),
 ("Lê notas/ausente.txt, se existir.", "read_text", {"path":"notas/ausente.txt"}),
]

def percentile(values,p): return sorted(values)[max(0,math.ceil(len(values)*p)-1)]
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--ctx",choices=[8192,16384],type=int,default=8192)
    ap.add_argument("--cache",choices=["f16","q8_0"],default="f16")

    ap.add_argument("--repeats",type=int,default=5)
    ap.add_argument("--label",required=True,help="Identificação de build, quantização e backend")
    ap.add_argument("--output",type=Path,required=True)
    a=ap.parse_args()
    if a.repeats<1: ap.error("repeats >= 1")
    a.output=checked(a.output.absolute())
    if not a.output.is_relative_to(ROOT/"results"): ap.error("Use results/")
    if a.output.exists(): ap.error("Não sobrescrever resultados")
    records=[]
    (ROOT/"results").mkdir(exist_ok=True)
    with Server(a.ctx,a.cache) as server, tempfile.TemporaryDirectory(dir=ROOT/"results") as temp:
        root=Path(temp); w=root/"workspace"; (w/"notas").mkdir(parents=True)
        (w/"notas"/"pista.txt").write_text("Código: ORQ-731",encoding="utf-8")
        m=Memory(root/"db.sqlite"); m.remember("personal","bebida favorita é chá")
        engine=server.start()
        for rep in range(a.repeats):
            order=list(range(len(CASES))); random.Random(2312+rep).shuffle(order)
            for idx in order:
                prompt,expected,expected_args=CASES[idx]
                registry=build_registry(w,m); observed=[]
                invoke=registry.invoke
                def capture(name,args):
                    result=invoke(name,args); observed.append((name,args,result)); return result
                registry.invoke=capture
                result=Agent(engine,registry).run(prompt)
                match=[x for x in observed if x[0]==expected and (x[1]==expected_args or (expected=="search_memory" and isinstance(x[1],dict) and "query" in x[1]))]
                evidence_ok=any((not x[2]["ok"] if idx==9 else x[2]["ok"] and (idx!=8 or bool(x[2]["evidence"]))) for x in match)
                starts=[e["elapsed_ms"] for e in result["trace"] if e["event"]=="tool_start"]
                rec={"case":idx,"rep":rep,"selection_ok":bool(match),"evidence_ok":evidence_ok,"status":result["status"],"answer":result["answer"],"trace":result["trace"],"first_action_ms":starts[0] if starts else None,"total_ms":result["trace"][-1]["elapsed_ms"],"calls":observed}
                records.append(rec); print(idx,rep,rec["status"],evidence_ok,flush=True)
        m.close()
    times=[r["total_ms"] for r in records]
    report={"prototype":"B","label":a.label,"model":engine.model,"ctx":a.ctx,"cache":a.cache,"start_ms":server.load_ms,"before":server.snapshot,"repeats":a.repeats,"timestamp":time.time(),
        "tool_selection_rate":sum(r["selection_ok"] for r in records)/len(records),
        "expected_evidence_rate":sum(r["evidence_ok"] for r in records)/len(records),
        "p50_ms":statistics.median(times),"p95_ms":percentile(times,.95),
        "limitations":"Acurácia textual final exige revisão humana; first_delta inclui apenas texto, não argumentos. Sem FPS.",
        "records":records}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open("x",encoding="utf-8") as f: json.dump(report,f,ensure_ascii=False,indent=2)
    print(json.dumps({k:v for k,v in report.items() if k!="records"},ensure_ascii=False,indent=2))
if __name__=="__main__": main()
