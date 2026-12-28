"""Ativação local. Apenas o trecho após o vocativo vira uma solicitação."""
from threading import Event,Thread
from .listen import Recognizer,record


def addressed(text):
    words=text.strip().split(maxsplit=1)
    if not words or words[0].casefold().strip(",.!?:") not in {"assistente","jarvis","járvis"}:
        return None
    return words[1].strip() if len(words)>1 else ""


class Standby:
    def __init__(self,queue):
        self.queue=queue
        self.stop=Event()
        self.thread=Thread(target=self.run,daemon=True)

    def run(self):
        recognizer=Recognizer()
        try:
            while not self.stop.is_set():
                def capture(feed):
                    if not self.stop.is_set():
                        record(self.stop,seconds=12,automatic=True,feed=feed,standby=True)
                utterance=recognizer.stream(capture,lambda _:None,cancel=self.stop,refine=lambda phrase:addressed(phrase) is not None)
                request=addressed(utterance)
                del utterance
                if request is not None and not self.stop.is_set():
                    self.queue.put(dict(event="wake",source=self,request=request))
                    return
        except Exception:
            if not self.stop.is_set():
                self.queue.put(dict(event="wake_error",source=self))
        finally:
            recognizer.close()
