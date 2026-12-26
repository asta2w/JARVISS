"""Áudio mono PCM16 a 16 kHz. Buffer em RAM só após clique, sem envio automático."""
import ctypes as c
import json
import time
from .server import ROOT, checked


def recognize(pcm):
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
    lib.vosk_recognizer_final_result.argtypes = [ptr]
    lib.vosk_recognizer_final_result.restype = char
    model = lib.vosk_model_new(str(checked(base/"vosk-model-small-pt-0.3")).encode())
    if not model:
        raise RuntimeError("Modelo de ditado indisponível")
    try:
        rec = lib.vosk_recognizer_new(model, 16000)
        if not rec:
            raise RuntimeError("Falha no reconhecedor")
        try:
            if lib.vosk_recognizer_accept_waveform(rec,pcm,len(pcm)) < 0:
                raise RuntimeError("Falha no áudio")
            return json.loads(lib.vosk_recognizer_final_result(rec))["text"]
        finally:
            lib.vosk_recognizer_free(rec)
    finally:
        lib.vosk_model_free(model)


def record(stop, seconds=8):
    import struct
    from ctypes import wintypes as w
    class Header(c.Structure):
        _fields_ = [("data",c.c_void_p),("length",w.DWORD),("recorded",w.DWORD),
                    ("user",c.c_size_t),("flags",w.DWORD),("loops",w.DWORD),
                    ("next",c.c_void_p),("reserved",c.c_size_t)]
    wave = c.WinDLL("winmm")
    handle = w.HANDLE()
    fmt = c.create_string_buffer(struct.pack("<HHIIHHH",1,1,16000,32000,2,16,0))
    raw = c.create_string_buffer(32000*seconds)
    header = Header(c.addressof(raw),len(raw))
    def check(code):
        if code:
            raise RuntimeError(f"Microfone indisponível ({code})")
    check(wave.waveInOpen(c.byref(handle),-1,fmt,0,0,0))
    args = handle,c.byref(header),c.sizeof(header)
    try:
        check(wave.waveInPrepareHeader(*args))
        try:
            check(wave.waveInAddBuffer(*args))
            check(wave.waveInStart(handle))
            end = time.monotonic()+seconds
            while not header.flags & 1 and time.monotonic()<end and not stop.wait(.04):
                pass
        finally:
            wave.waveInReset(handle)
            wave.waveInUnprepareHeader(*args)
    finally:
        wave.waveInClose(handle)
    return raw.raw[:header.recorded]
