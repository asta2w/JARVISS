"""Teste sintético em memória. Não abre o microfone nem toca som."""
import json
import time
import re
from jarvis.voice import Voice
from jarvis.listen import recognize
from jarvis.server import ROOT


def distance(a,b):
    row=list(range(len(b)+1))
    for i,first in enumerate(a):
        last=row
        row=[i+1]
        for j,second in enumerate(b):
            row.append(min(row[j]+1,last[j+1]+1,last[j]+(first!=second)))
    return row[-1]


def test():
    rows=[]
    for sentence in ("Que horas são agora?", "Abra o navegador.", "Mostre a minha agenda.",
                     "Quero ler as minhas notas.", "Vamos conversar sobre o projeto.",
                     "Procure um arquivo na pasta.", "Ative as legendas.", "Quanto espaço eu tenho no computador?"):
        start=time.perf_counter()
        data=Voice().speak(sentence,True)
        mid=time.perf_counter()
        text=recognize(data)
        end=time.perf_counter()
        expected=re.findall(r"\w+",sentence.casefold())
        rows.append(dict(input=sentence,output=text,tts_ms=round(1000*(mid-start)),asr_ms=round(1000*(end-mid)),
                         seconds=len(data)/32000,words=len(expected),errors=distance(expected,text.split())))
        print(text,flush=True)
    (ROOT/"results").mkdir(exist_ok=True)
    out=ROOT/"results"/f"voice-{time.time_ns()}.json"
    out.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf8")
    print("WER",sum(r["errors"] for r in rows)/sum(r["words"] for r in rows))


if __name__=="__main__":
    test()
