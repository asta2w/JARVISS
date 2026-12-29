"""M3 lab. Explicit conversation-only scope, never inferred by keyword."""
from threading import Event
from time import time_ns,monotonic
import json
from jarvis.core import Agent
from jarvis.server import Server,ROOT,BUILD
from jarvis.tools import Registry
from jarvis.chat import summarize

CASES=(
    (("Projeto Coral usa Norte e projeto Coral Azul usa Sul. Apenas teoria até eu autorizar. Qual é o recurso do Coral Azul?","Sul"),
     ("Inverta os recursos dos dois projetos. Continuamos só na teoria. Qual o recurso atual do Coral?","Sul"),
     ("Vamos falar de outra coisa. Quanto é 15 menos 6?","9"),
     ("Norte vale 17 e Sul vale 46. Quanto vale o recurso atual do Coral?","46")),
    (("Considere apenas esta hipótese. Atlas Verde tem 83 caixas. Atlas tem 29. Quantas caixas tem Atlas?","29"),
     ("Eles trocaram todas as caixas entre si. Qual é a quantidade atual do Atlas Verde?","29"),
     ("Após a troca, some 5 ao total do Atlas. Responda apenas com o número.","88")),
)


def run():
    rows=[]
    with Server(model="4B",ctx=8192,vision=False) as server:
        engine=server.start(Event())
        for family in CASES:
            agent=Agent(engine,Registry())
            agent.contract="Converse em português. Use os dados fornecidos na conversa e as correções mais recentes. Responda só com o valor solicitado. Nenhum acesso ao computador."
            for prompt,expected in family:
                start=monotonic()
                result=agent.run(prompt)
                answer=result["answer"]
                stats=summarize(result["trace"])
                rows.append(dict(prompt=prompt,expected=expected,answer=answer,
                                 elapsed_ms=round(1000*(monotonic()-start)),
                                 exact=result["status"]=="answered" and not stats["tools"] and
                                 answer.strip().rstrip(".").casefold()==expected.casefold(),**stats))
                print(expected,answer[:100],flush=True)
        report=dict(model=server.model,build=BUILD,backend=server.backend,load_ms=server.load_ms,
                    ctx=server.ctx,tools=False,rows=rows)
    out=ROOT/"results"/f"scope-{time_ns()}.json"
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(out.name,flush=True)


if __name__=="__main__":
    run()
