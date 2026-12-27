"""Isolated Nomic comparison using invented facts, never state/memory.db."""
import argparse
import json
import re
import statistics
import subprocess
import time
from datetime import datetime, timezone
from .archive import sha256
from jarvis.embeddings import Nomic, SHA, SIZE
from jarvis.memory import Memory
from jarvis.server import ROOT, checked

FACTS = (
    "O animal favorito de Aurora e o gato.",
    "Breno usa uma bicicleta para ir ao trabalho.",
    "Clara prefere respostas curtas e diretas.",
    "Davi faz backup dos documentos toda sexta-feira.",
    "Elisa e alergica a amendoim.",
    "Fabio pratica violino nas tardes de domingo.",
    "O projeto ficticio se chama Nebula.",
    "Heloisa mora perto da biblioteca municipal.",
)
CASES = (
    ("qual felino Aurora adora?", 0), ("como Breno se desloca ate o emprego?", 1),
    ("Clara gosta de explicacoes sucintas?", 2), ("quando Davi guarda copias dos arquivos?", 3),
    ("qual alimento Elisa deve evitar?", 4), ("que instrumento Fabio toca no fim de semana?", 5),
    ("nome da iniciativa ficticia", 6), ("qual lugar de leitura fica proximo de Heloisa?", 7),
    ("temperatura do oceano em Marte", None), ("codigo postal de Saturno", None),
)


def evaluate(mem):
    rows = []
    for question, target in CASES:
        t = time.perf_counter()
        results = mem.search(question)
        latency = (time.perf_counter() - t) * 1000
        ids = [item["id"] - 1 for item in results]
        rows.append({"query": question, "expected": target, "returned": ids,
                     "ms": round(latency, 3), "mode": mem.index.mode if mem.index else "lexical"})
    positive = [r for r in rows if r["expected"] is not None]
    negative = [r for r in rows if r["expected"] is None]
    times = sorted(r["ms"] for r in rows)
    return {"recall_at_1": sum(r["returned"][:1] == [r["expected"]] for r in positive)/len(positive),
            "recall_at_5": sum(r["expected"] in r["returned"] for r in positive)/len(positive),
            "negative_empty": sum(not r["returned"] for r in negative),
            "p50_ms": statistics.median(times), "p95_ms": times[-1], "cases": rows}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true", required=True)
    parser.add_argument("--label", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{2,63}", args.label):
        parser.error("Invalid unique label")
    destination = checked(ROOT / "results" / ("memory-" + args.label + ".json"))
    if destination.exists():
        parser.error("Output already exists")
    started = time.perf_counter()
    with Nomic() as provider:
        load_ms = (time.perf_counter() - started) * 1000
        lexical, hybrid = Memory(":memory:"), Memory(":memory:", embedder=provider)
        try:
            for fact in FACTS:
                lexical.remember("semantic", fact)
                hybrid.remember("semantic", fact)
            report = {"kind": "real_local_cpu_embedding", "created_utc": datetime.now(timezone.utc).isoformat(),
                      "model_sha256": SHA, "model_bytes": SIZE, "load_ms": round(load_ms, 3),
                      "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                      "threads": 2, "context": 2048, "threshold": hybrid.index.threshold,
                      "dimension": 768, "hardware": "Ryzen 5 5500 / RX 7600 / 16 GB",
                      "lexical": evaluate(lexical), "hybrid_cold": evaluate(hybrid), "hybrid_warm": evaluate(hybrid)}
            report["valid"] = all(row["mode"] == "hybrid"
                for phase in ("hybrid_cold", "hybrid_warm") for row in report[phase]["cases"])
        finally:
            lexical.close()
            hybrid.close()
    with destination.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
    print("Report SHA256:", sha256(destination), "valid:", report["valid"])
    if not report["valid"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
