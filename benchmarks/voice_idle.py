"""Real idle-release smoke test on a shortened laboratory timer."""
from time import sleep,monotonic,time_ns
import json
from jarvis.listen import WhisperService
from jarvis.voice import Voice
from jarvis.server import ROOT

def run():
    service=WhisperService();service.idle_seconds=.5
    report={"synthetic":True,"microphone_used":False,"lab_idle_seconds":.5,"production_idle_seconds":60}
    try:
        pcm=Voice().speak("O teste local terminou.",True)
        result=service.transcribe(pcm)
        proc=service.proc
        report["recognized"]=result
        report["owned_started"]=proc is not None and proc.poll() is None
        t=monotonic()
        while proc is not None and proc.poll() is None and monotonic()-t<8:
            sleep(.1)
        report["released"]=proc is not None and proc.poll() is not None and service.proc is None
        report["release_ms"]=round((monotonic()-t)*1000)
    finally:
        service.close()
        p=ROOT/"results"/f"voice-idle-{time_ns()}.json"
        with p.open("x",encoding="utf8") as f:json.dump(report,f,ensure_ascii=False,indent=2)
        print("REPORT",p.name,json.dumps(report,ensure_ascii=True))
if __name__=="__main__":run()
