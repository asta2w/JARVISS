"""Cenários com o modelo real, catálogo fictício e captura da própria janela de teste."""
import json
import tempfile
import time
from pathlib import Path
from threading import Event
from unittest.mock import patch

from benchmarks.control import fixture
from jarvis.server import ROOT
from jarvis.session import Session


def main():
    base=ROOT/"results"
    base.mkdir(exist_ok=True)
    log=base/f"integration-{time.time_ns()}.jsonl"
    with tempfile.TemporaryDirectory(dir=base) as directory,patch("jarvis.session.STATE",Path(directory)), \
         log.open("x",encoding="utf8") as out:
        session=Session()
        try:
            decisions=[]
            def deny(detail):
                decisions.append(detail)
                return False
            def run(text,**kwargs):
                session.history.clear()
                result=session.run(text,lambda _:None,Event(),approve=deny,**kwargs)
                print(result["status"],result["answer"][:150],flush=True)
                print(json.dumps(dict(prompt=text,**result),ensure_ascii=False),file=out,flush=True)
                return result
            with patch("jarvis.windows.windows",return_value=[]), \
                 patch("jarvis.windows.applications",return_value={"arquivador": "simulado","orbita":"simulado"}):
                first=run("Preciso abrir o aplicativo Orbita. Encontre e abra pra mim.")
                print("Pedidos de aprovação",len(decisions),flush=True)
            session.close()
            with fixture("reverse") as window:
                image=window.png()
                second=run("Leia a imagem. Qual é a única opção marcada na tela? Responda apenas com o nome.",window=window,png=image)
            print("Autorização recusada",first["status"]=="denied" and len(decisions)==1)
            print("Acerto visual","grade" in second["answer"].casefold())
        finally:
            session.close()


if __name__=="__main__":
    main()
