"""Resumo local dos turnos concluídos. Nenhum conteúdo da conversa é emitido."""
import json
import math
from collections import defaultdict
from jarvis.server import STATE, checked


def summarize_turns(rows):
    groups=defaultdict(list)
    for row in rows:
        if not isinstance(row,dict) or row.get("type")!="turn": continue
        key=("voz" if row.get("voice") else "texto/indefinido",
             "com carga" if row.get("load_ms") else "sem carga registrada",
             "com ferramenta" if row.get("tools") else "sem ferramenta")
        groups[key].append(row)
    result=[]
    for key,group in groups.items():
        ok=[row for row in group if row.get("status")=="answered"]
        report=dict(group=list(key),attempts=len(group),answered=len(ok))
        for field in ("first_text_ms","total_ms","tokens_s","first_action_ms"):
            values=sorted(row[field] for row in ok if type(row.get(field)) in (int,float) and math.isfinite(row[field]))
            if values:
                report[field]={"n":len(values),**{f"p{p}":values[math.ceil(p*len(values)/100)-1] for p in (50,95)}}
        result.append(report)
    return result


def read(path):
    if path.is_file() and path.stat().st_nlink==1:
        with path.open(encoding="utf8") as rows:
            for line in rows:
                try: yield json.loads(line)
                except json.JSONDecodeError: continue


if __name__=="__main__":
    print(json.dumps(summarize_turns(read(checked(STATE/"diagnostico.jsonl"))),ensure_ascii=False,indent=2))
