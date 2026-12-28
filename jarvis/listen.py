"""Áudio PCM16 mono local. O modo de conversa é habilitado pelo usuário."""
import atexit
import ctypes as c
import http.client
import io
import json
import secrets
import socket
import subprocess
import threading
import time
import wave
from .server import ROOT, checked


class WhisperService:
    """Whisper.cpp local HTTP service. Vosk keeps live partials; Whisper refines the final utterance."""
    def __init__(self):
        self.proc=None
        self.lock=threading.Lock()
        self.last_error=""
        self.host="127.0.0.1"
        self.port=8178
        self.verified=False
        self.root=ROOT/"runtime"/"voice"/"whisper"
        self.binary=self.root/"bin"/"whisper-server.exe"
        self.model=self.root/"ggml-small.bin"

    def _ready(self,timeout=.15):
        if self.verified:
            try:
                with socket.create_connection((self.host,self.port),timeout=timeout):
                    return True
            except OSError:
                self.verified=False
                return False
        conn=http.client.HTTPConnection(self.host,self.port,timeout=timeout)
        try:
            conn.request("GET","/")
            response=conn.getresponse()
            banner=response.read(2048)
            self.verified=(response.status==200 and b"Whisper.cpp Server" in banner)
            return self.verified
        except (OSError,http.client.HTTPException):
            return False
        finally:
            conn.close()

    def _start(self):
        if self._ready(): return True
        if not self.binary.is_file() or not self.model.is_file():
            self.last_error="Whisper local não instalado"
            return False
        try:
            self.proc=subprocess.Popen(
                [str(self.binary),"-m",str(self.model),"-t","2","-l","pt","-ng","-nt",
                 "--host",self.host,"--port",str(self.port),"--inference-path","/v1/audio/transcriptions"],
                cwd=str(self.binary.parent),stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            deadline=time.monotonic()+35
            while time.monotonic()<deadline:
                if self.proc.poll() is not None:
                    self.last_error="whisper-server encerrou durante a inicialização"
                    self.proc=None
                    return False
                if self._ready(): return True
                time.sleep(.15)
            self.last_error="tempo esgotado ao iniciar Whisper"
            self.close()
            return False
        except (OSError,ValueError) as exc:
            self.last_error=str(exc)[:180]
            self.close()
            return False

    @staticmethod
    def _wav(pcm):
        out=io.BytesIO()
        with wave.open(out,"wb") as audio:
            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(16000)
            audio.writeframes(pcm)
        return out.getvalue()

    def transcribe(self,pcm):
        if not pcm: return None
        with self.lock:
            if not self._start(): return None
            boundary="----JARVIS"+secrets.token_hex(16)
            wav_data=self._wav(pcm)
            parts=[]
            def field(name,value,filename=None,content_type=None):
                head=f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\""
                if filename: head+=f"; filename=\"{filename}\""
                head+="\r\n"
                if content_type: head+=f"Content-Type: {content_type}\r\n"
                parts.extend((head.encode(),b"\r\n",value if isinstance(value,bytes) else str(value).encode(),b"\r\n"))
            field("model","whisper-1")
            field("language","pt")
            field("response_format","json")
            field("file",wav_data,"audio.wav","audio/wav")
            parts.append(f"--{boundary}--\r\n".encode())
            body=b"".join(parts)
            conn=http.client.HTTPConnection(self.host,self.port,timeout=75)
            try:
                conn.request("POST","/v1/audio/transcriptions",body=body,
                             headers={"Content-Type":f"multipart/form-data; boundary={boundary}"})
                response=conn.getresponse()
                raw=response.read()
                if response.status!=200:
                    raise RuntimeError(f"Whisper HTTP {response.status}: {raw[:180].decode(errors='replace')}")
                result=json.loads(raw.decode("utf-8"))
                text=(result.get("text") or "").strip()
                self.last_error=""
                return text or None
            except (OSError,ValueError,RuntimeError,http.client.HTTPException) as exc:
                self.last_error=str(exc)[:180]
                return None
            finally:
                conn.close()

    def close(self):
        proc=self.proc
        self.proc=None
        self.verified=False
        if proc and proc.poll() is None:
            proc.terminate()
            try: proc.wait(timeout=3)
            except subprocess.TimeoutExpired: proc.kill()


WHISPER=WhisperService()
atexit.register(WHISPER.close)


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
        audio=bytearray()
        previous=""
        def feed(chunk):
            nonlocal previous
            audio.extend(chunk)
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
            final=" ".join(parts+[json.loads(lib.vosk_recognizer_final_result(rec))["text"]]).strip()
            return WHISPER.transcribe(bytes(audio)) or final
        finally:
            lib.vosk_recognizer_free(rec)

    def decode(self,pcm):
        if not self.model: self.lib,self.model=load_model()
        lib=self.lib
        rec=lib.vosk_recognizer_new(self.model,16000)
        if not rec: raise RuntimeError("Falha no reconhecedor")
        try:
            refined=WHISPER.transcribe(pcm)
            if refined: return refined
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
