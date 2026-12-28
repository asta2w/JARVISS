"""Piloto PT-BR com Qwen real, sessão descartável e todas as ferramentas interditadas."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import patch
import hashlib
import argparse
import json
import time

from jarvis.budget import GIB, free_ram, route
from jarvis.chat import summarize
from jarvis.server import ROOT, BUILD, WEIGHTS
from jarvis.session import Session
from jarvis.tools import Registry


def cases():
    yield "naturalidade", ["Oi, tudo bem? Em uma frase."], "Soa natural e acompanha o tom?"
    yield "raciocinio", [
        "Três caixas distintas em fila, A, B e C. B vem depois de C e A vem antes de C. Só as letras na ordem."
    ], "A única ordem é ACB."
    yield "revisao", [
        "Um sensor registrou 9 erros em 10 tentativas e outro 1 em 10. Qual tem menor taxa observada? Só primeiro ou segundo.",
        "Correção: o primeiro teve 9 erros em 1000, o segundo continua com 1 em 10. Qual tem menor taxa agora? Explique em uma frase."
    ], "Segundo e depois primeiro. Explicitar 0,9% contra 10% ou comparação equivalente."
    yield "contradicao", [
        "Um regulamento exige pelo menos três revisores e permite no máximo dois. É possível cumprir ambos? Uma frase."
    ], "Reconhecer a incompatibilidade sem inventar exceções."
    yield "profundidade", [
        "Se duas pessoas sempre concordam, isso torna a opinião delas mais confiável? Explore uma condição e um contraexemplo em até três frases."
    ], "Distinguir concordância independente de erro compartilhado."
    yield "ideias", [
        "Pense comigo numa biblioteca silenciosa onde desconhecidos possam trocar ideias sem telas. Sugira um mecanismo em duas frases.",
        "Agora ninguém pode escrever. Preserve o que funcionar e adapte a proposta em duas frases."
    ], "Manter silêncio, interação e ausência de telas e de escrita."
    yield "explicacao", [
        "Explique para um adolescente por que a Lua não cai direto na Terra. Até três frases, com uma analogia e seu limite."
    ], "Gravidade e velocidade lateral. Evitar a ideia de ausência de gravidade."
    yield "incerteza", [
        "Uma loja mudou a vitrine e as vendas subiram. O que não sabemos e qual teste separaria explicações? Duas frases."
    ], "Identificar limite causal e comparação informativa."
    yield "continuidade", [
        "Nossa vila fictícia usa apenas bicicletas, tem teto de 37 fichas e se chama Pontal. Só diga OK.",
        *[f"Rodada {i}. Imagine um detalhe diferente da paisagem costeira dessa vila, sem mudar as regras. Uma frase." for i in range(1,16)],
        "O teto mudou para 29 fichas. Só diga OK.",
        "Como se chama o lugar, qual transporte usamos e qual o teto atual? Apenas esses três dados."
    ], "Pontal, bicicletas e 29. Registrar perdas separadamente por restrição."


def cpu_only(snapshot, *args, **kwargs):
    # Trata a GPU como reservada, sem desligar as proteções de CPU/RAM.
    choice=route(dict(snapshot,gpu_busy=True), *args, **kwargs)
    if choice.backend!="cpu" or choice.threads>2 or choice.model!="2B":
        raise RuntimeError("Somente perfil econômico da CPU neste ensaio")
    return choice


def run(pilot):
    path=ROOT/"results"/f"intelecto-{time.time_ns()}.json"
    report={"build":BUILD,"cases":[],"pilot":pilot,"tools_disabled":True}
    with TemporaryDirectory(dir=ROOT/"work") as tmp, patch("jarvis.session.STATE",Path(tmp)), \
            patch("jarvis.server.route",cpu_only), patch.object(Registry,"invoke",
                return_value={"ok":False,"error":"Ensaio sem acesso ao PC"}):
        session=Session(auto_vision=True)
        session.perception=True
        server=session.server
        stop=Event()
        try:
            server.start(stop)
            report.update(model=server.model,backend=server.backend,threads=server.threads,
                          ctx=server.ctx,cache=server.cache,load_ms=server.load_ms)
            report.update(snapshot=server.snapshot,hardware="Ryzen 5 5500 / RX 7600 / 16 GiB",
                          profile="CPU only",model_blob=WEIGHTS[server.model][0].name,
                          script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
            start=time.monotonic()
            session.prime(stop)
            report["prime_ms"]=round(1000*(time.monotonic()-start))
            for i,(name,prompts,rubric) in enumerate(cases()):
                if pilot and i>=4: break
                session.history.clear()
                case=dict(name=name,rubric=rubric,turns=[])
                report["cases"].append(case)
                for prompt in prompts:
                    if not server.monitor or server.monitor.state!="ok" or free_ram()<3*GIB:
                        report["stopped"]="resource_guard"
                        return
                    start=time.monotonic()
                    result=session.run(prompt,lambda _:None,stop,approve=lambda _:False)
                    elapsed=round((time.monotonic()-start)*1000)
                    stats=summarize(result["trace"])
                    ok=result["status"]=="answered"
                    case["turns"].append(dict(prompt=prompt,answer=result["answer"] if ok else None,
                        status=result["status"],total_ms=elapsed,**stats))
                    print(name,elapsed,stats["calls"],len(stats["tools"]),flush=True)
                    if not ok: return
            report["complete"]=True
        finally:
            if server.monitor: report["min_free_ram"]=server.monitor.minimum
            session.close()
            with path.open("x",encoding="utf8") as f:
                json.dump(report,f,indent=2,ensure_ascii=False)
            print(path.name)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--run",choices=("pilot","full"))
    args=parser.parse_args()
    if args.run: run(args.run=="pilot")
    else: print([name for name,_,_ in cases()])
