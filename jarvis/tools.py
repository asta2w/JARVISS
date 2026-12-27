import json
import platform
import stat
import os
from .server import checked
import time
from datetime import datetime
from pathlib import Path, PureWindowsPath
from dataclasses import dataclass
from typing import Callable

@dataclass
class Tool:
    name: str
    description: str
    fields: dict
    run: Callable
    def spec(self):
        return {"type":"function","function":{"name":self.name,"description":self.description,
            "parameters":{"type":"object","properties":{key:{"type":"string","description":val} for key,val in self.fields.items()},
                          "required":list(self.fields),"additionalProperties":False}}}

class MissingProof(Exception):
    pass


class StaleTarget(Exception):
    """O executor confirmou que não houve efeito."""


class Registry:
    def __init__(self):
        from .evidence import Evidence
        self.evidence = Evidence()
        self.entries = {}
        self.compact = False
        self.revealed = set()
        self.blocked = False
        self.private = False
        self.observe = None
        self.effects = set()
        self.available=lambda name:True
    def add(self, tool, *, effect=False):
        if tool.name in self.entries: raise ValueError("Ferramenta duplicada")
        self.entries[tool.name] = tool
        if effect:
            self.effects.add(tool.name)
    def specs(self):
        visible={"observe_screen","local_time","system_info","discover_capabilities"} | self.revealed
        return [t.spec() for t in self.entries.values() if self.available(t.name)
                and (not self.compact or self.observe or t.name in visible)]
    def invoke(self, name, args):
        result = self._invoke(name,args)
        self.evidence.observe(getattr(self,"plan",None), name, result)
        return result

    def _invoke(self,name,args):
        start = time.perf_counter()
        try:
            if self.blocked:
                raise PermissionError("Permissão revogada")
            tool = self.entries[name]
            if not isinstance(args, dict) or set(args) != set(tool.fields) or any(not isinstance(x,str) or len(x)>2000 for x in args.values()):
                raise ValueError("Argumentos inválidos")
            result = tool.run(**args)
            if self.compact and name=="discover_capabilities":
                names={r["name"] for r in result if r["name"]!=name}
                self.revealed.update(names or self.entries)
                if names & {"get_plan","start_plan","update_plan","list_active_plans","revise_plan"}:
                    self.revealed.update({"get_plan","start_plan","update_plan","list_active_plans","revise_plan"})
                if names & {"search_memory","remember","revise_memory"}:
                    self.revealed.update({"search_memory","remember","revise_memory"})
                if names & {"list_files","read_text"}: self.revealed.update({"list_files","read_text"})
                if names & {"list_apps","attach_window","activate_app"}:
                    self.revealed.update({"list_apps","attach_window","activate_app"})
            if name.startswith("routine_") or name in ("adapt_style","search_research","activate_app","list_apps","remember","revise_memory","save_note"):
                self.private=True
            return {"ok":True,"evidence":result,"ms":round((time.perf_counter()-start)*1000,3)}
        except Exception as exc:
            if isinstance(exc,MissingProof):
                return {"ok":False,"precondition":True,"missing_proof":True,"error":"Etapa sem prova válida. Confira o resultado da etapa atual ou marque como bloqueada."}
            if isinstance(exc,StaleTarget):
                return {"ok":False,"error":"Interface alterada antes da ação. Nenhum efeito.",
                        "precondition":True,"stale":True,"ms":round((time.perf_counter()-start)*1000,3)}
            if isinstance(exc, PermissionError):
                self.blocked=True
            if isinstance(exc,KeyError) and name in ("activate_app","attach_window"):
                return {"ok":False,"error":"Nenhum efeito. Consulte list_apps e use o identificador exato.",
                        "precondition":True,"ms":round((time.perf_counter()-start)*1000,3)}
            message = {FileNotFoundError:"Arquivo inexistente",PermissionError:"Permissão negada. Pare.",
                       RuntimeError:"Resultado não confirmado. Não repita.",
                       KeyError:"Alvo ou ferramenta ausente",ValueError:"Argumentos ou caminho inválidos"}
            return {"ok":False,"error":message.get(type(exc),type(exc).__name__),"ms":round((time.perf_counter()-start)*1000,3)}

def system_info():
    import ctypes, shutil
    buf=(ctypes.c_ulonglong*8)()
    buf[0]=64
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(buf):
        raise ctypes.WinError()
    return {"os":platform.system(),"release":platform.release(),"arch":platform.machine(),
            "ram_livre_GiB":round(buf[2]/2**30,2),"C_livre_GiB":round(shutil.disk_usage("C:/").free/2**30,2)}


def build_registry(workspace, memory, apps=None):
    root = checked(Path(workspace).absolute())
    def resolve(path):
        if not path or PureWindowsPath(path).anchor or ":" in path or "\x00" in path:
            raise ValueError("Use caminho relativo ao workspace")
        for piece in PureWindowsPath(path).parts:
            if piece == ".." or piece.endswith((" ", ".")) or os.path.isreserved(piece):
                raise ValueError("Caminho inválido")
        return checked(root / path)
    def read_text(path):
        p = resolve(path)
        if p.suffix.lower() not in (".txt",".md",".csv",".json"):
            raise ValueError("Formato não permitido")
        info = p.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("Exige arquivo regular sem outros links")
        with p.open("rb") as f: data = f.read(8193)
        if len(data)>8192: raise ValueError("Arquivo maior que 8 KiB")
        return {"path":path,"text":data.decode("utf-8"),"bytes":len(data)}
    def list_dir(path):
        from itertools import islice
        items = sorted(islice(resolve(path).iterdir(),101),key=lambda p:p.name)
        return {"path":path,"entries":[p.name for p in items[:100]],"truncated":len(items)>100}
    r = Registry()
    r.memory = memory
    r.add(Tool("local_time","Consulta a data e a hora local reais.",{},lambda:{"time":datetime.now().astimezone().isoformat(timespec="seconds")}))
    r.add(Tool("system_info","Consulta sistema, arquitetura, RAM livre e espaço do disco C.",{},system_info))
    r.add(Tool("list_files","Descobre arquivos. Liste a raiz e use read_text para obter o conteúdo.",{"path":"Use . por padrão ou nome da subpasta."},list_dir))
    r.add(Tool("read_text","Lê texto local no workspace autorizado, até 8 KiB.",{"path":"Caminho relativo."},read_text))
    r.add(Tool("search_memory","Recupera memórias explícitas do proprietário.",{"query":"Termos para recuperar."},memory.search))
    if apps:
        from .panel import launch
        r.add(Tool("launch_app","Abre apenas o painel de teste do JARVIS e verifica a janela.",
                   {"app":"Valor permitido: painel"},launch),effect=True)
    return r
