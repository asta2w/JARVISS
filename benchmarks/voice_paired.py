"""Paired synthetic Portuguese ASR benchmark, no live microphone or recordings.
Uses installed SAPI, Vosk and owned whisper.cpp; one local server, no downloads.
"""
from pathlib import Path
from time import perf_counter, time_ns
from statistics import median
import re
import json
from jarvis.server import ROOT
from jarvis.voice import Voice
from jarvis.listen import Recognizer, WhisperService
from benchmarks.voice import distance

SENTENCES=(
 "Que horas s\u00e3o agora?",
 "Abra o navegador.",
 "Mostre a minha agenda.",
 "Quero ler as minhas notas.",
 "Vamos conversar sobre o projeto.",
 "Procure um arquivo na pasta.",
 "Ative as legendas.",
 "Quanto espa\u00e7o eu tenho no computador?",
 "N\u00e3o desligue o microfone.",
 "N\u00e3o apague nenhum arquivo.",
 "Fale com a Fernanda depois das dezessete horas.",
 "O n\u00famero da entrega \u00e9 quarenta e dois.",
 "Abra a c\u00f3pia e preserve o original.",
 "Apenas leia o texto, sem enviar nenhuma mensagem.",
)
def words(value): return re.findall(r"\w+",(value or "").casefold())

def run():
    rows=[]
    vosk=Recognizer(); whisper=WhisperService()
    report={"synthetic":True,"microphone_used":False,"recordings_persisted":False,
            "whisper_model":"ggml-small","whisper_threads":2,"rows":rows}
    try:
        for index,sentence in enumerate(SENTENCES):
            voice=Voice()
            t=perf_counter(); pcm=voice.speak(sentence,True); tts=round((perf_counter()-t)*1000)
            if not pcm: raise RuntimeError("SAPI returned empty audio")
            t=perf_counter(); v=vosk.decode(pcm,refine=False); vms=round((perf_counter()-t)*1000)
            t=perf_counter(); w=whisper.transcribe(pcm); wms=round((perf_counter()-t)*1000)
            ref=words(sentence)
            row={"id":index+1,"input":sentence,"seconds":round(len(pcm)/32000,3),"tts_ms":tts,
                 "vosk":{"text":v,"ms":vms,"errors":distance(ref,words(v))},
                 "whisper":{"text":w,"ms":wms,"errors":distance(ref,words(w)),"failed":w is None,
                            "diagnostic":whisper.last_error if w is None else None},"words":len(ref)}
            rows.append(row)
            print(index+1,repr(v),repr(w),vms,wms,flush=True)
    finally:
        vosk.close(); whisper.close()
        total=sum(r["words"] for r in rows)
        for model in ("vosk","whisper"):
            times=[r[model]["ms"] for r in rows]
            report[model]={"wer":sum(r[model]["errors"] for r in rows)/total if total else None,
                       "p50_ms":median(times) if times else None,
                       "first_ms":times[0] if times else None,"cases":len(times),
                       "failures":sum(bool(r[model].get("failed")) for r in rows)}
        report["complete"]=len(rows)==len(SENTENCES)
        output=ROOT/"results"/f"voice-paired-{time_ns()}.json"
        with output.open("x",encoding="utf8") as f: json.dump(report,f,ensure_ascii=False,indent=2)
        print("REPORT",output.name,{m:report[m] for m in ("vosk","whisper")},flush=True)

if __name__=="__main__": run()
