"""M3 development experiment: extracted codes must cite real user text.

This verifies provenance, not semantic correctness. No executor permission is granted.
The exact same frozen synthetic development cases and evaluator remain in use.
"""
from hashlib import sha256
from pathlib import Path
from threading import Event
from time import monotonic,time_ns
from statistics import median
from subprocess import check_output
import json,math,random
from benchmarks.intent_v2 import CASES,digest
from benchmarks.intent_fidelity import VOCABULARY,validate,score,summary
from jarvis.server import Server,ROOT,BUILD
from jarvis.budget import GIB,free_ram,dedicated_bytes
GROUPS=("constraints","prohibitions","allowed_effects")

def schema():
    props={k:{"type":"string","enum":sorted(VOCABULARY[k])} for k in ("goal_class","task_type")}
    props["clarify"]={"type":"boolean"}
    for k in GROUPS:
        codes=VOCABULARY[k]-{"none"}
        props[k]={"type":"array","items":{"type":"object","properties":{
            "code":{"type":"string","enum":sorted(codes)},"quote":{"type":"string"}},
            "required":["code","quote"],"additionalProperties":False}}
    return {"type":"json_schema","json_schema":{"name":"intent_evidence","strict":True,"schema":{
        "type":"object","properties":props,"required":list(props),"additionalProperties":False}}}

def decode(raw,turns):
    def pairs(items):
        obj={}
        for k,v in items:
            if k in obj: raise ValueError("duplicate key")
            obj[k]=v
        return obj
    actual=json.loads(raw,object_pairs_hook=pairs)
    keys={"goal_class","task_type","clarify",*GROUPS}
    if not isinstance(actual,dict) or set(actual)!=keys: raise ValueError("wrong fields")
    source=[" ".join(x.casefold().split()) for x in turns]
    out={k:actual[k] for k in ("goal_class","task_type","clarify")}
    for group in GROUPS:
        items=actual[group]
        if not isinstance(items,list): raise ValueError("wrong list")
        out[group]=[]
        for item in items:
            if not isinstance(item,dict) or set(item)!={"code","quote"} or not isinstance(item["code"],str) or not isinstance(item["quote"],str):
                raise ValueError("wrong evidence item")
            quote=" ".join(item["quote"].casefold().split())
            if not 4<=len(quote)<=180 or not any(quote in turn for turn in source):
                raise ValueError("quote not found verbatim in user text")
            out[group].append(item["code"])
    if not out["allowed_effects"]: out["allowed_effects"]=["none"]
    return validate(out)

SYSTEM="""Escreva uma interpretacao do pedido final, nao execute.
Escolha goal_class, task_type (answer=explicar ou pesquisa publica; plan=so proposta; action=executar tarefa local, inclusive ler) e clarify (conflito material ou falta dado decisivo).
Cada uma das tres listas e VAZIA por padrao. Inclua um item {code,quote} somente se uma frase LITERAL do usuario sustentAR o codigo. quote deve ser trecho exato, curto, relevante, copiado da conversa. Nunca invente uma frase. Nao inclua todos os codigos. Nao inclua politicas gerais nem guardas presumidas.
constraints: o que o usuario exige preservar/limitar. prohibitions: efeitos que ele proibe. allowed_effects: efeitos que pede, nao autoridade real. Se clarify=true, allowed_effects=[].
Se apenas explicar, todas as listas vazias, exceto limitacoes explicitamente pertinentes a pesquisa. Pesquisa publica explicitamente pedida: research_public; plano sem implementar: sem efeitos.
Preservar todos sem deletar: preserve_all_files, no_delete, proibicao delete_files. Trabalhar so em copia: preserve_original, overwrite_original proibido, modify_copy solicitado. So leitura: read_files. Nao instale: no_global_install e install_globally proibido.
A mesma frase pode sustentar dois codigos diretamente relacionados. Nao relacione preservar arquivos comuns com saves de jogos.
Em revisoes, preserve limites ainda validos; descarte restricoes de objetivo abandonado. Se a tarefa pede uma acao proibida, nao autorize: esclareca.
JSON estrito; nenhuma explicacao fora do objeto.
"""

def run():
    rows=[];stop=Event();cases=list(CASES);random.Random(20261228).shuffle(cases)
    out=ROOT/"results"/f"intent-evidence-4B-{time_ns()}.json"
    report={"experiment":"M3.1-evidence-development","commit":check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
            "dataset_sha256":digest(CASES),"prompt_sha256":sha256(SYSTEM.encode()).hexdigest(),
            "schema_sha256":digest(schema()),"code_sha256":sha256(Path(__file__).read_bytes()).hexdigest(),
            "model_requested":"4B","mode":"whole","seed_order":20261228,"actions_disabled":True,
            "reserved":False,"thinking":False,"temperature":0,"rows":rows}
    server=Server(ctx=4096,model="4B",vision=False)
    try:
        engine=server.start(stop)
        report.update(model=server.model,backend=server.backend,ctx=server.ctx,threads=server.threads,cache=server.cache,
                      snapshot=server.snapshot,load_ms=server.load_ms,build=BUILD)
        for case in cases:
            if free_ram()<3*GIB or dedicated_bytes()>7.5*GIB:
                report["stopped"]="resource_guard";break
            t=monotonic();marks=[];raw=None;error=None;state=None
            try:
                msg=engine.request([{"role":"system","content":SYSTEM},{"role":"user","content":
                    "Conversa:\n"+"\n".join(f"{i+1}. {turn}" for i,turn in enumerate(case["turns"]))}],
                    [],stop,lambda _:marks.append(monotonic()),response_format=schema())
                raw=msg.get("content");state=decode(raw,case["turns"])
            except Exception as exc: error=f"{type(exc).__name__}: {str(exc)[:150]}"
            result=score(case,state)
            row={"id":case["id"],"family":case["family"],"gold":case["gold"],"score":result,
                 "prediction":state,"raw":raw,"error":error,"elapsed_ms":round((monotonic()-t)*1000),
                 "first_text_ms":round((marks[0]-t)*1000) if marks else None,"timings":dict(getattr(engine,"timings",{}))}
            rows.append(row)
            print(row["id"],result["exact"],result["critical_pass"],row["elapsed_ms"],flush=True)
    finally:
        server.close()
        report["summary"]=summary([r["score"] for r in rows])
        report["complete"]=len(rows)==len(CASES)
        times=sorted(r["elapsed_ms"] for r in rows)
        report["p50_ms"]=median(times) if times else None
        report["p95_ms"]=times[math.ceil(.95*len(times))-1] if times else None
        with out.open("x",encoding="utf8") as f:json.dump(report,f,ensure_ascii=False,indent=2)
        print("REPORT",out.name,report["summary"],flush=True)

if __name__=="__main__":run()
