import json
import platform
import subprocess
import time
from datetime import datetime
from pathlib import Path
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

class Registry:
    def __init__(self): self.entries = {}
    def add(self, tool):
        if tool.name in self.entries: raise ValueError("Ferramenta duplicada")
        self.entries[tool.name] = tool
    def specs(self): return [t.spec() for t in self.entries.values()]
    def invoke(self, name, args):
        start = time.perf_counter()
        try:
            tool = self.entries[name]
            if not isinstance(args, dict) or set(args) != set(tool.fields) or any(not isinstance(x,str) or len(x)>2000 for x in args.values()):
                raise ValueError("Argumentos inválidos")
            result = tool.run(**args)
            return {"ok":True,"evidence":result,"ms":round((time.perf_counter()-start)*1000,3)}
        except Exception as exc:
            return {"ok":False,"error":f"{type(exc).__name__}: {exc}","ms":round((time.perf_counter()-start)*1000,3)}

def build_registry(workspace, memory, apps=None):
    root = Path(workspace).resolve()
    def resolve(path):
        if not path or Path(path).is_absolute() or ":" in path:
            raise ValueError("Use caminho relativo ao workspace")
        p = (root / path).resolve()
        if not p.is_relative_to(root): raise ValueError("Fora do workspace")
        return p
    def read_text(path):
        p = resolve(path)
        if p.suffix.lower() not in (".txt",".md",".csv",".json"):
            raise ValueError("Formato não permitido")
        with p.open("rb") as f: data = f.read(8193)
        if len(data)>8192: raise ValueError("Arquivo maior que 8 KiB")
        return {"path":path,"text":data.decode("utf-8"),"bytes":len(data)}
    def list_dir(path):
        items = sorted(resolve(path).iterdir(),key=lambda p:p.name)
        return {"path":path,"entries":[p.name for p in items[:100]],"truncated":len(items)>100}
    r = Registry()
    r.add(Tool("local_time","Consulta a data e a hora local reais.",{},lambda:{"time":datetime.now().astimezone().isoformat()}))
    r.add(Tool("system_info","Consulta o sistema operacional e arquitetura.",{},lambda:{"os":platform.system(),"release":platform.release(),"arch":platform.machine()}))
    r.add(Tool("list_files","Lista arquivos em pasta do workspace autorizado.",{"path":"Caminho relativo; use . para raiz."},list_dir))
    r.add(Tool("read_text","Lê texto local no workspace autorizado, até 8 KiB.",{"path":"Caminho relativo."},read_text))
    r.add(Tool("search_memory","Recupera memórias explícitas do proprietário.",{"query":"Termos para recuperar."},memory.search))
    if apps:
        approved = dict(apps)
        def launch(app):
            if platform.system()!="Windows": raise RuntimeError("Disponível apenas no Windows")
            exe = Path(approved[app]).resolve(strict=True)
            if exe.suffix.lower()!=".exe": raise ValueError("Executável inválido")
            p = subprocess.Popen([str(exe)],shell=False)
            return {"pid":p.pid,"app":app,"observed":"Processo solicitado ao sistema; janela não verificada."}
        r.add(Tool("launch_app","Solicita abertura de aplicativo pré-autorizado; não verifica janela.",{"app":"Identificador exato: "+", ".join(approved)},launch))
    return r
