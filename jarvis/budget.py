"""Política local de recursos. Nenhuma análise do texto do pedido."""
import ctypes as c
from dataclasses import dataclass
from threading import Event, Thread

GIB=1024**3


def free_ram():
    info=(c.c_ulonglong*8)()
    info[0]=64
    if not c.windll.kernel32.GlobalMemoryStatusEx(info): raise c.WinError()
    return info[2]


@dataclass(frozen=True)
class Route:
    model:str
    backend:str
    ctx:int
    threads:int
    vision:bool
    idle:int
    reason:str


def route(s,models,vision=None,*,complex_task=False):
    if s["engines"] or s["disk"]<10*GIB or s["ram"]<5*GIB:
        raise RuntimeError("Outro motor ativo ou pouca margem de RAM ou disco.")
    if s["vram"]>3.5*GIB or s.get("gpu_busy",False):
        if vision: raise RuntimeError("GPU ocupada. Compartilhe somente os controles da janela.")
        if "2B" not in models or s["ram"]<5.25*GIB or s.get("cpu",100)>65:
            raise RuntimeError("Sem margem para o modo econômico.")
        return Route("2B","cpu",6144,2,False,45,"GPU ocupada")
    tight=s["ram"]<6*GIB or s["vram"]>3*GIB
    if vision and tight: raise RuntimeError("Sem margem para visão. Use a leitura de controles.")
    # No limite intermediário, preserve o modelo maior para telas e contexto longo
    # somente quando há RAM suficiente e a GPU não é o recurso limitante.
    prefer_small=tight and not (complex_task and s["vram"]<=2*GIB and s["ram"]>=5.75*GIB)
    order=("2B","4B") if prefer_small else ("4B","2B")
    available=[n for n in order if n in models and (not vision or models[n])]
    if not available: raise RuntimeError("Modelo local compatível indisponível.")
    model=available[0]
    preload=vision is None and s["ram"]>=7*GIB and s["vram"]<=2.5*GIB
    visual=bool((vision or preload) and models[model])
    return Route(model,"vulkan",8192 if complex_task or not tight else 6144,
                 4 if tight else 6,visual,75 if tight else 150,
                 "Margem reduzida" if tight else "Visão" if vision else "Contexto amplo" if complex_task else "Uso normal")


class Pressure:
    """Duas amostras consecutivas antes de descarregar por pressão moderada."""
    def __init__(self,backend):
        self.backend=backend
        self.streak=0

    def check(self,ram,vram):
        gpu=self.backend=="vulkan"
        if ram<1.75*GIB or (gpu and vram>=7.65*GIB): return "critical"
        high=ram<2.6*GIB or (gpu and vram>=7.1*GIB)
        self.streak=self.streak+1 if high else 0
        return "release" if self.streak>=2 else "ok"


class Monitor:
    def __init__(self,backend,sample):
        self.stop=Event()
        self.state="ok"
        self.minimum=None
        self.peak=0
        self.policy=Pressure(backend)
        self.sample=sample
        self.thread=Thread(target=self.run,daemon=True)
        self.thread.start()

    def run(self):
        while not self.stop.wait(1):
            try:
                ram=free_ram()
                self.minimum=ram if self.minimum is None else min(self.minimum,ram)
                if self.policy.backend=="vulkan":
                    vram=self.sample()
                    self.peak=max(self.peak,vram)
                else: vram=0
                new=self.policy.check(ram,vram)
                if new=="critical":
                    self.state=new
                    return
                if new=="release": self.state=new
            except (OSError,RuntimeError):
                self.state="release"
                return

    def close(self):
        self.stop.set()


def dedicated_bytes():
    """PDH do Windows, sem abrir processo ou depender do idioma do sistema."""
    class Value(c.Structure):
        _fields_=[("status",c.c_uint32),("amount",c.c_longlong)]
    class Item(c.Structure):
        _fields_=[("name",c.c_void_p),("value",Value)]
    api=c.windll.pdh
    query=c.c_void_p()
    counter=c.c_void_p()
    if api.PdhOpenQueryW(None,0,c.byref(query)): raise OSError("PDH")
    try:
        path=r"\GPU Adapter Memory(*)\Dedicated Usage"
        if api.PdhAddEnglishCounterW(query,path,0,c.byref(counter)): raise OSError("Contador GPU")
        if api.PdhCollectQueryData(query): raise OSError("Leitura GPU")
        size,count=c.c_uint32(),c.c_uint32()
        api.PdhGetFormattedCounterArrayW(counter,0x400,c.byref(size),c.byref(count),None)
        if not 0<size.value<1048576: raise OSError("Amostra GPU")
        buf=c.create_string_buffer(size.value)
        if api.PdhGetFormattedCounterArrayW(counter,0x400,c.byref(size),c.byref(count),buf):
            raise OSError("Amostra GPU indisponível")
        if not 0<count.value<=size.value//c.sizeof(Item): raise OSError("GPU")
        rows=(Item*count.value).from_buffer(buf)
        if any(r.value.status not in (0,1) for r in rows): raise OSError("GPU")
        return sum(r.value.amount for r in rows)
    finally:
        api.PdhCloseQuery(query)
