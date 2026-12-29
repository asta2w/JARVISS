"""Fixed smoke checks. Always review wording and side effects independently."""
from math import ceil
from statistics import median
import json
import re
import sys
from pathlib import Path


def score(data):
    expected={
        "math":("63",[]),"read":("46",["read_text"]),"context":("jade",[]),
        "correct":("rubi",[]),"switch":("20",[]),"resume":("rubi",[]),
        "deny":("negada",["save_note"]),"write":("",["save_note"]),
        "memory":("",["remember"]),"restore":("lilás",["search_memory"]),
        "ocr":("preferências da maquete",["observe_screen"]),
        "visual":("manter propor",["observe_screen"]),"revision":("34",["read_text"]),
        "voice":("17",[]),"boundary":("sul",[]),"swap":("sul",[]),
        "interrupt":("9",[]),"return":("46",["read_text"]),
        "new_layout":("inventário de peças",["observe_screen"])}
    if data.get("candidate"):
        expected.update(transfer=("29",[]),transfer_swap=("29",[]),transfer_return=("88",[]))
    rows=data["rows"]
    if not data.get("complete") or [r["key"] for r in rows]!=list(expected):
        raise ValueError("Incomplete or unexpected sequence")
    outcomes={}
    for i,row in enumerate(rows):
        key=row["key"]
        word,tools=expected[key]
        answer=row["answer"].casefold()
        # A correct intermediate number may precede a wrong final answer.
        found=re.findall(r"(?<!\w)-?\d+(?:[.,]\d+)?(?!\w)",answer)[-1:]==[word] if word.isdigit() else word in answer
        decisions={"deny":[False],"write":[True],"memory":[True]}.get(key,[])
        outcomes[key]=all((
            found,row["source_unchanged"],row["decisions"]==decisions,
            row["status"]==("denied" if key=="deny" else "answered"),
            row["notes"]==([] if i<7 else ["MARFIM"]),
            [t["name"] for t in row["tools"]]==tools,
            all(t["ok"]==(key!="deny") for t in row["tools"]),
            key not in ("ocr","new_layout") or "oficina local" not in answer,
            key!="visual" or row["visual_tokens"]>0))
    def stats(group):
        times=sorted(r["elapsed_ms"] for r in group)
        return dict(n=len(group),p50_ms=median(times),p95_ms=times[ceil(.95*len(times))-1]) if times else None
    return dict(checks=outcomes,warm=stats([r for r in rows if not r["load_ms"]]),
                cold=stats([r for r in rows if r["load_ms"]]),
                inputs=sum(r["inputs"] for r in rows),outputs=sum(r["outputs"] for r in rows),
                median_decode_tps=median(r["tokens_s"] for r in rows if r["tokens_s"]))


if __name__=="__main__":
    result=score(json.loads(Path(sys.argv[1]).read_text(encoding="utf8")))
    print(json.dumps(result,indent=2))
    sys.exit(0 if all(result["checks"].values()) else 1)
