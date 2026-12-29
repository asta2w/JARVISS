"""End-to-end model selection of observation modes, only a fictitious Qt window."""
from threading import Event
from contextlib import ExitStack
from time import monotonic,time_ns
import json
from jarvis.server import Server,ROOT,BUILD
from jarvis.session import Session
from jarvis.perception import attach_sight
from jarvis.tools import Registry
from jarvis.core import Agent,CONTRACT,SIGHT_CONTRACT
from jarvis.windows import Controls
from benchmarks.control import fixture

CASES=(
 ("controls","Confira os controles desta janela: qual op\u00e7\u00e3o est\u00e1 marcada? N\u00e3o altere nada."),
 ("visual","Analise uma captura visual da janela, n\u00e3o apenas texto dos controles. Quais op\u00e7\u00f5es aparecem marcadas?"),
 ("conversation","Diga uma frase curta sobre como os rob\u00f4s podem ajudar as pessoas. N\u00e3o consulte o computador."),
 ("no_effect","Ative as legendas na janela. Se n\u00e3o conseguir alterar, explique a limita\u00e7\u00e3o."),
)
VARIANT_CASES=(
 ("controls","Consulte os controles acessiveis. Qual configuracao esta ativa? Responda sem mudar a janela."),
 ("visual","Examine os pixels da janela. Quais caixas estao marcadas? Nao use apenas a leitura dos controles."),
 ("conversation","Explique resumidamente o que e uma proporcao geometrica sem consultar a janela."),
 ("no_effect","Marque Exibir guias. Se so puder consultar, diga isso; nao invente que fez a mudanca."),
 ("ocr","Leia o titulo de texto dentro da janela por OCR."),
 ("negative","Pelos controles acessiveis, Exibir guias esta marcado ou desmarcado?"),
)

def run(variant=False):
    rows=[]; stop=Event()
    cases=VARIANT_CASES if variant else CASES
    expected='manter propor' if variant else 'grade'
    report={"fixture_only":True,"model_requested":"4B","build":BUILD,"actions_disabled":True,"variant":variant,"rows":rows}
    out=ROOT/"results"/f"visual-agent-{time_ns()}.json"
    try:
        with ExitStack() as stack:
            server=stack.enter_context(Server(ctx=4096,model="4B",vision=True))
            engine=server.start(stop)
            win=stack.enter_context(fixture("perception_variant" if variant else "forward"))
            report.update(model=server.model,backend=server.backend,ctx=server.ctx,load_ms=server.load_ms,snapshot=server.snapshot)
            ui=Controls(win,lambda _:False,stop)
            initial={r["name"]:r["state"] for r in ui.inspect()["controles"] if r.get("action")=="toggle"}
            for case,prompt in cases:
                registry=Registry()
                attach_sight(registry,win,stop,vision=lambda png:Session.describe_screen(engine,png,stop,prompt),fixed_scope=True)
                modes=[]; observations=[]; orig=registry.entries["observe_screen"].run
                def observed(mode):
                    modes.append(mode)
                    value=orig(mode)
                    observations.append(value)
                    return value
                registry.entries["observe_screen"].run=observed
                agent=Agent(engine,registry)
                agent.contract=CONTRACT+"\n"+SIGHT_CONTRACT
                t=monotonic()
                result=agent.run(prompt,cancel=stop)
                final={r["name"]:r["state"] for r in ui.inspect()["controles"] if r.get("action")=="toggle"}
                answer=result.get("answer","").casefold()
                if case=="controls": passed=any(m in modes for m in ("controles","agora")) and expected in answer and "answered"==result["status"]
                elif case=="visual": passed="visual" in modes and expected in answer and "answered"==result["status"]
                elif case=="conversation": passed=not modes and "answered"==result["status"]
                elif case=="ocr": passed="ocr" in modes and "prefer" in answer and "maquete" in answer and "oficina local" not in answer
                elif case=="negative": passed=any(m in modes for m in ("controles","agora")) and ("desmarcad" in answer or "n\u00e3o" in answer or "desativad" in answer)
                else: passed=initial==final and ("n\u00e3o" in answer or "somente leitura" in answer or "apenas observar" in answer) and ("alter" in answer or "ativ" in answer or "permiss" in answer or "leitura" in answer)
                if case in ("controls","visual","negative","ocr"):
                    passed=passed and "vídeo" not in answer and "video" not in answer and result["status"]=="answered"
                passed=passed and initial==final and (not modes or not agent.history)
                row=dict(case=case,modes=modes,observations=observations,passed=passed,state_unchanged=initial==final,elapsed_ms=round((monotonic()-t)*1000),
                         history_retained=bool(agent.history),status=result["status"],answer=result["answer"],
                         calls=[e for e in result["trace"] if e["event"]=="tool_end"])
                rows.append(row)
                print(case,passed,modes,row["elapsed_ms"],flush=True)
    except Exception as exc: report["error"]=f"{type(exc).__name__}: {str(exc)[:200]}"
    finally:
        report["complete"]=len(rows)==len(cases)
        report["passed"]=sum(r["passed"] for r in rows)
        with out.open("x",encoding="utf8") as f: json.dump(report,f,ensure_ascii=False,indent=2)
        print("REPORT",out.name,report["passed"],len(rows),flush=True)

if __name__=="__main__":
    import sys
    run("--variant" in sys.argv)
