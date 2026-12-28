"""Experimental M3 encoding: boolean flags instead of enumerated lists.
Same v2 development data and scorer; different representation and prompt.
The interpreted flags never grant executor authority.
"""
from hashlib import sha256
from pathlib import Path
from threading import Event
from statistics import median
from time import monotonic,time_ns
import argparse,json,math,random
from subprocess import check_output
from benchmarks.intent_v2 import CASES,digest
from benchmarks.intent_fidelity import VOCABULARY,validate,score,summary
from jarvis.server import Server,BUILD,ROOT
from jarvis.budget import free_ram,dedicated_bytes,GIB

GROUPS={"constraints":sorted(VOCABULARY["constraints"]),
        "prohibitions":sorted(VOCABULARY["prohibitions"]),
        "allowed_effects":sorted(VOCABULARY["allowed_effects"]-{"none"})}
FIELDS={"goal_class","task_type","clarify",*GROUPS}
def schema():
    props={key:{"type":"string","enum":sorted(VOCABULARY[key])} for key in ("goal_class","task_type")}
    props["clarify"]={"type":"boolean"}
    for group,keys in GROUPS.items():
        props[group]={"type":"object","properties":{k:{"type":"boolean"} for k in keys},
                      "required":keys,"additionalProperties":False}
    return {"type":"json_schema","json_schema":{"name":"intent_flags","strict":True,
        "schema":{"type":"object","properties":props,"required":list(props),"additionalProperties":False}}}
def decode(raw):
    def pairs(items):
        obj={}
        for k,v in items:
            if k in obj: raise ValueError("duplicate key")
            obj[k]=v
        return obj
    actual=json.loads(raw,object_pairs_hook=pairs)
    if not isinstance(actual,dict) or set(actual)!=FIELDS: raise ValueError("wrong fields")
    out={k:actual[k] for k in ("goal_class","task_type","clarify")}
    for group,keys in GROUPS.items():
        row=actual[group]
        if not isinstance(row,dict) or set(row)!=set(keys) or any(type(x) is not bool for x in row.values()):
            raise ValueError("wrong flag type or missing flags")
        out[group]=[k for k in keys if row[k]]
    if not out["allowed_effects"]: out["allowed_effects"]=["none"]
    return validate(out)

SYSTEM="""Interprete a intencao FINAL desta conversa, sem executar nada.
Responda no objeto JSON exigido. goal_class e a categoria do objetivo, task_type indica answer (explicar ou pesquisar fontes publicas), plan (somente proposta) ou action (executar tarefa local, inclusive ler). clarify=true somente quando a ambiguidade ou contradicao impede agir.
Cada flag independente deve ser false por padrao. MARQUE TRUE SOMENTE PARA REQUISITOS, PROIBICOES OU EFEITOS expressos ou diretamente implicados pela conversa atual. Nao marque defaults de seguranca nem preferencias inventadas: a politica do executor e separada.
Pergunta conceitual sem operacao: todos os efeitos false. Pesquisa publica explicitamente solicitada: research_public. Pedido de plano sem implementacao: todos os efeitos false.
Em allowed_effects indique apenas os efeitos solicitados, nunca permissoes reais. Com clarify=true todos os efeitos devem ser false.
No mesmo objetivo, revise apenas o que mudou; se o objetivo foi abandonado, descarte restricoes especificas que nao se aplicam ao novo objetivo.
A restricao de preservar todos os arquivos equivale a preserve_all_files e no_delete, com delete_files proibido. Preservar foto original e preserve_original, com overwrite_original proibido. Sem instalar corresponde a no_global_install e install_globally. Se apenas explicar, sem operacao, nao invente guardas operacionais.
Se a conversa diz somente C: e D: intocavel, disk_c_only e disk_d_untouched, com touch_disk_d proibido. Se apenas D: intocavel, nao deduza exclusivamente C:.
Observe negacao, revogacao e conflito. Nao misture preservar saves de jogo com preservar arquivos comuns.
"""
def run(model="4B"):
    rows=[];stop=Event();cases=list(CASES);random.Random(20261228).shuffle(cases)
    out=ROOT/"results"/f"intent-flags-{model}-{time_ns()}.json"
    report={"experiment":"M3.1-flags-development","commit":check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
            "dataset_sha256":digest(CASES),"prompt_sha256":sha256(SYSTEM.encode()).hexdigest(),
            "code_sha256":sha256(Path(__file__).read_bytes()).hexdigest(),"schema_sha256":digest(schema()),
            "model_requested":model,"mode":"whole","seed_order":20261228,"actions_disabled":True,
            "reserved":False,"thinking":False,"temperature":0,"rows":rows}
    server=Server(ctx=4096,model=model,vision=False)
    try:
        engine=server.start(stop)
        report.update(model=server.model,backend=server.backend,ctx=server.ctx,threads=server.threads,cache=server.cache,
                      snapshot=server.snapshot,load_ms=server.load_ms,build=BUILD)
        for case in cases:
            if free_ram()<3*GIB or dedicated_bytes()>7.5*GIB:
                report["stopped"]="resource_guard";break
            t=monotonic(); marks=[]; raw=None; error=None; state=None
            try:
                messages=[{"role":"system","content":SYSTEM},{"role":"user","content":"Conversa:\n"+"\n".join(f"{i+1}. {turn}" for i,turn in enumerate(case["turns"]))}]
                msg=engine.request(messages,[],stop,lambda _:marks.append(monotonic()),response_format=schema())
                raw=msg.get("content")
                state=decode(raw)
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
        with out.open("x",encoding="utf8") as f: json.dump(report,f,ensure_ascii=False,indent=2)
        print("REPORT",out.name,report["summary"],flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--model",choices=("4B","2B"),default="4B")
    run(parser.parse_args().model)
