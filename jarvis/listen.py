"""Áudio PCM16 mono local. O modo de conversa é habilitado pelo usuário."""
import ctypes as c
import json
import time
from .server import ROOT, checked


def load_model():
    base = checked(ROOT/"runtime"/"voice")
    lib = c.CDLL(str(checked(base/"vosk"/"libvosk.dll")))
    ptr, char = c.c_void_p, c.c_char_p
    lib.vosk_set_log_level(-1)
    lib.vosk_model_new.argtypes = [char]
    lib.vosk_model_new.restype = ptr
    lib.vosk_model_free.argtypes = [ptr]
    lib.vosk_recognizer_new.argtypes = [ptr, c.c_float]
    lib.vosk_recognizer_new.restype = ptr
    lib.vosk_recognizer_free.argtypes = [ptr]
    lib.vosk_recognizer_accept_waveform.argtypes = [ptr, char, c.c_int]
    for method in ("vosk_recognizer_result","vosk_recognizer_partial_result"):
        fn=getattr(lib,method)
        fn.argtypes=[ptr]
        fn.restype=char
    lib.vosk_recognizer_final_result.argtypes = [ptr]
    lib.vosk_recognizer_final_result.restype = char
    model = lib.vosk_model_new(str(checked(base/"vosk-model-small-pt-0.3")).encode())
    if not model:
        raise RuntimeError("Modelo de ditado indisponível")
    return lib,model


class Recognizer:
    def __init__(self):
        self.model=None

    def stream(self,capture,preview):
        """Processa blocos enquanto a pessoa fala. Só o resultado final pode virar um pedido."""
        if not self.model: self.lib,self.model=load_model()
        lib=self.lib
        rec=lib.vosk_recognizer_new(self.model,16000)
        if not rec: raise RuntimeError("Falha no reconhecedor")
        parts=[]
        previous=""
        def feed(chunk):
            nonlocal previous
            done=lib.vosk_recognizer_accept_waveform(rec,chunk,len(chunk))
            if done<0: raise RuntimeError("Falha no áudio")
            if done:
                parts.append(json.loads(lib.vosk_recognizer_result(rec))["text"])
                partial=""
            else:
                partial=json.loads(lib.vosk_recognizer_partial_result(rec))["partial"]
            phrase=" ".join(parts+[partial]).strip()
            if phrase and phrase!=previous:
                preview(phrase)
                previous=phrase
        try:
            capture(feed)
            parts.append(json.loads(lib.vosk_recognizer_final_result(rec))["text"])
            return " ".join(parts).strip()
        finally:
            lib.vosk_recognizer_free(rec)

    def decode(self,pcm):
        if not self.model: self.lib,self.model=load_model()
        lib=self.lib
        rec=lib.vosk_recognizer_new(self.model,16000)
        if not rec: raise RuntimeError("Falha no reconhecedor")
        try:
            if lib.vosk_recognizer_accept_waveform(rec,pcm,len(pcm))<0:
                raise RuntimeError("Falha no áudio")
            return json.loads(lib.vosk_recognizer_final_result(rec))["text"]
        finally:
            lib.vosk_recognizer_free(rec)

    def close(self):
        if self.model:
            self.lib.vosk_model_free(self.model)
            self.model=None


def recognize(pcm):
    recognizer=Recognizer()
    try: return recognizer.decode(pcm)
    finally: recognizer.close()


class Silence:
    """Blocos de 100 ms. Descarta ruído curto e encerra após 800 ms de pausa."""
    def __init__(self):
        self.voiced=self.quiet=0
        self.noise=100

    def feed(self,pcm):
        samples=memoryview(pcm).cast("h")
        if not samples: return False
        rms=(sum(v*v for v in samples)/len(samples))**.5
        if rms>max(270,self.noise*2.5):
            self.voiced+=1
            self.quiet=0
        else:
            self.noise=.9*self.noise+.1*rms
            self.quiet+=1
            if self.voiced<3 and self.quiet>=3: self.voiced=0
        return self.voiced>=3 and self.quiet>=8


class SpeechGate:
    """Guarda 300 ms antes do som, sem enviar silêncio ocioso ao Vosk."""
    def __init__(self):
        from collections import deque
        self.detector=Silence()
        self.buffer=deque(maxlen=3)
        self.started=False

    def push(self,chunk,feed):
        ended=self.detector.feed(chunk)
        if not self.started:
            self.buffer.append(chunk)
            if self.detector.voiced<2: return False
            self.started=True
            while self.buffer: feed(self.buffer.popleft())
        else: feed(chunk)
        return ended or (self.detector.quiet>=6 and self.started)


def record(stop, seconds=8, automatic=False, feed=None, standby=False):
    import struct,itertools
    if standby and not feed: raise ValueError("Falta o consumidor de áudio")
    from ctypes import wintypes as w
    class Header(c.Structure):
        _fields_ = [("data",c.c_void_p),("length",w.DWORD),("recorded",w.DWORD),
                    ("user",c.c_size_t),("flags",w.DWORD),("loops",w.DWORD),
                    ("next",c.c_void_p),("reserved",c.c_size_t)]
    wave = c.WinDLL("winmm")
    handle = w.HANDLE()
    fmt = c.create_string_buffer(struct.pack("<HHIIHHH",1,1,16000,32000,2,16,0))
    raw=c.create_string_buffer(32000*(2 if standby else seconds))
    length=3200
    blocks=[Header(c.addressof(raw)+offset,length) for offset in range(0,len(raw),length)]
    prepared=[]
    silence=Silence()
    def check(code):
        if code: raise RuntimeError(f"Microfone indisponível ({code})")
    check(wave.waveInOpen(c.byref(handle),-1,fmt,0,0,0))
    try:
        for header in blocks:
            args=handle,c.byref(header),c.sizeof(header)
            check(wave.waveInPrepareHeader(*args))
            prepared.append(header)
            check(wave.waveInAddBuffer(*args))
        check(wave.waveInStart(handle))
        gate=SpeechGate()
        end=float("inf") if standby else time.monotonic()+seconds
        for header in (itertools.cycle(blocks) if standby else blocks):
            while not header.flags & 1 and time.monotonic()<end and not stop.wait(.025):
                pass
            if stop.is_set() or time.monotonic()>=end: break
            chunk=c.string_at(header.data,header.recorded)
            if standby:
                if gate.push(chunk,feed): break
                if gate.started and end==float("inf"): end=time.monotonic()+seconds
                c.memset(header.data,0,length)
                header.recorded=0
                check(wave.waveInAddBuffer(handle,c.byref(header),c.sizeof(header)))
                continue
            if feed: feed(chunk)
            if automatic and silence.feed(chunk): break
    finally:
        wave.waveInReset(handle)
        for header in prepared:
            wave.waveInUnprepareHeader(handle,c.byref(header),c.sizeof(header))
        wave.waveInClose(handle)
    if feed: return b""
    return b"".join(c.string_at(h.data,h.recorded) for h in prepared if h.recorded)
