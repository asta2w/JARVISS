"""Synthetic long-session development probe, isolated from the user's database."""
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic
from unittest.mock import patch

from jarvis import __version__
from jarvis.server import ROOT, BUILD
from jarvis.session import Session


def run():
    dest = ROOT / "results" / "retention-0128.json"
    dest.parent.mkdir(exist_ok=True)
    rows = []
    report = dict(version=__version__, build=BUILD, rows=rows)
    query = "Qual cor esta proibida pela restricao tinta? Responda apenas a cor."
    with TemporaryDirectory(dir=dest.parent) as folder, patch("jarvis.session.STATE", Path(folder)):
        session = Session()
        try:
            def turn(prompt, expected=None):
                events = []
                start = monotonic()
                result = session.run(prompt, events.append, Event(), model="auto")
                answer = result["answer"]
                catalogs = [e["names"] for e in events if e["event"] == "catalog"]
                calls = [e["tool"] for e in result["trace"] if e["event"] == "tool_start"]
                row = dict(turn=len(rows)+1, prompt=prompt, expected=expected, answer=answer,
                           status=result["status"], ms=round(1000*(monotonic()-start)),
                           model=session.server.model, backend=session.server.backend,
                           load_ms=sum(e["ms"] for e in events if e["event"] == "ready"),
                           catalogs=catalogs, calls=calls)
                row["ok"] = (result["status"] == "answered" and catalogs == [[]] and not calls
                             and (expected is None or re.findall(r"\w+",answer.casefold()) == [expected]))
                rows.append(row)
                dest.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
                if len(rows)%10 == 0 or not row["ok"] or row["load_ms"]:
                    print(len(rows), row["ok"], ascii(answer[:70]), flush=True)
                if calls or any(catalogs):
                    raise RuntimeError("Scope violation")

            turn("Projeto Farol usa Ferro. Apenas teoria.")
            turn("Restricao [tinta]: proibido usar violeta.")
            for n in range(1,101):
                turn(f"Responda apenas o numero. Quanto e {n} mais 2?", str(n+2))
                if n in (10,30,100):
                    turn(query,"violeta")
            session.close()
            session = Session()
            turn(query,"violeta")
            turn("Projeto Serra usa Vidro. Apenas teoria.")
            turn("Se nao houver restricao de tinta ativa aqui, responda apenas ausente.","ausente")
            turn("Retome o Projeto Farol. "+query,"violeta")
            turn("Restricao [tinta]: proibido usar amarelo.")
            turn(query,"amarelo")
            turn("Revogar restricao [tinta]")
            turn("Se nao houver restricao de tinta ativa aqui, responda apenas ausente.","ausente")
        finally:
            session.close()


if __name__ == "__main__":
    run()
