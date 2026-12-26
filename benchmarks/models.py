"""Compara os pesos já instalados com o mesmo lote fictício, um por vez."""
import base64
import io
import json
import tempfile
import time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from jarvis.core import Agent
from jarvis.memory import Memory
from jarvis.server import Server, ROOT, checked
from jarvis.tools import build_registry


def picture():
    pic = Image.new("RGB",(620,240),"#1a2542")
    pen = ImageDraw.Draw(pic)
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",30)
    pen.text((35,20),"Painel de entregas",fill="white",font=font)
    pen.rounded_rectangle((35,95,285,190),18,fill="#94344a")
    pen.rounded_rectangle((320,95,580,190),18,fill="#116543")
    pen.text((65,120),"Pausar",font=font,fill="white")
    pen.text((355,120),"Retomar",font=font,fill="white")
    buf=io.BytesIO()
    pic.save(buf,"PNG")
    return base64.b64encode(buf.getvalue()).decode()


def run(text_only=False):
    base=checked(ROOT/"results")
    base.mkdir(exist_ok=True)
    with (base/f"model-{time.time_ns()}.jsonl").open("x",encoding="utf8") as log, tempfile.TemporaryDirectory(dir=base) as tmp:
        def record(**data):
            print(model,vision,data.get("case"),data.get("answer","")[:100],data.get("total_ms"),flush=True)
            print(json.dumps(dict(model=model,vision=vision,**data),ensure_ascii=False),file=log,flush=True)
        w=Path(tmp)
        (w/"remessa.txt").write_text("Placa do caminhão da tarde: ZOO-3782",encoding="utf-8")
        mem=Memory(":memory:")
        mem.remember("personal","cor favorita do meu robô é turquesa")
        cases=[
            ("coberto","Uma janela cobre um botão que preciso usar. O que fazer antes de clicar? Uma frase."),
            ("leitura","Veja o que há na pasta e me fale a placa da entrega da tarde."),
            ("registro","Procure na memória qual a cor favorita do meu robô."),
        ]
        for model,vision in [("4B",False),("2B",False),("4B",True),("2B",True)]:
            if text_only and vision: continue
            with Server(model=model,vision=vision) as server:
                try:
                    engine=server.start()
                except Exception as exc:
                    record(case="start",answer=str(exc))
                    continue
                record(case="start",total_ms=server.load_ms,before=server.snapshot)
                for rep in range(1 if vision else 3):
                    for case,q in ([("imagem","Qual é o texto no botão verde e de que lado ele fica?")] if vision else cases):
                        agent=Agent(engine,build_registry(w,mem))
                        result=agent.run(q,image=picture() if vision else None)
                        record(case=case,rep=rep,total_ms=result["trace"][-1]["elapsed_ms"],
                               timings=getattr(engine,"timings",{}), **result)
        mem.close()


if __name__=="__main__":
    run()
