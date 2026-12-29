import json
import platform
import subprocess
import shutil
import urllib.request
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
    choices: dict | None = None
    def spec(self):
        props={key:{"type":"string","description":val} for key,val in self.fields.items()}
        for key,values in (self.choices or {}).items():
            props[key]["enum"]=list(values)
        return {"type":"function","function":{"name":self.name,"description":self.description,
            "parameters":{"type":"object","properties":props,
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
        if getattr(self,"cognitive_scope",None)=="scenario":
            return []
        visible={"observe_screen","local_time","system_info","discover_capabilities"} | self.revealed
        return [t.spec() for t in self.entries.values() if self.available(t.name)
                and (not self.compact or self.observe or t.name in visible)]
    def invoke(self, name, args):
        plan=getattr(self,"plan",None)
        before=None
        if plan and plan["status"]=="active" and name in ("list_files","read_text") and isinstance(args,dict):
            step=plan["steps"][plan["current_step"]]
            if name==step.get("tool") and args.get("path")==step.get("resource") and "criterion" in step:
                try: before=self.snapshot(name,args["path"])
                except (OSError,ValueError,KeyError,TypeError): pass
        result = self._invoke(name,args)
        self.evidence.observe(getattr(self,"plan",None), name, result, self, args, before)
        return result

    def _invoke(self,name,args):
        start = time.perf_counter()
        try:
            if getattr(self,"cognitive_scope",None)=="scenario":
                raise PermissionError("O estado cognitivo esta em modo teorico; ferramentas e efeitos estao bloqueados")
            if self.blocked:
                raise PermissionError("Permissão revogada")
            tool = self.entries[name]
            if not isinstance(args, dict) or set(args) != set(tool.fields) or any(not isinstance(x,str) or len(x)>2000 for x in args.values()):
                raise ValueError("Argumentos inválidos")
            if any(args[key] not in choices for key,choices in (tool.choices or {}).items()):
                raise ValueError("Argumentos fora das opcoes permitidas")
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
            if isinstance(exc,FileNotFoundError) and name=="read_text":
                return {"ok":False,"error":"Caminho tentado ausente. Confira a raiz com list_files(path='.') antes de concluir que o arquivo nao existe. Use o nome exato retornado, sem inventar pastas.",
                        "ms":round((time.perf_counter()-start)*1000,3)}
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


def _ollama_ready():
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags",timeout=.5) as response:
            return response.status==200
    except (OSError,ValueError):
        return False


def _ensure_ollama():
    if _ollama_ready(): return None
    executable=shutil.which("ollama.exe") or shutil.which("ollama")
    if not executable:
        raise RuntimeError("Ollama local não foi encontrado no PATH")
    env=os.environ.copy()
    env.update({"OLLAMA_HOST":"127.0.0.1:11434","OLLAMA_MAX_LOADED_MODELS":"1","OLLAMA_NUM_PARALLEL":"1"})
    proc=subprocess.Popen([executable,"serve"],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,env=env,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    deadline=time.monotonic()+20
    while time.monotonic()<deadline:
        if proc.poll() is not None:
            raise RuntimeError("Ollama encerrou durante a inicialização")
        if _ollama_ready(): return proc
        time.sleep(.25)
    proc.terminate()
    try: proc.wait(timeout=3)
    except subprocess.TimeoutExpired: proc.kill()
    raise RuntimeError("Ollama local não respondeu em 20 segundos")


def _stop_owned_ollama(proc):
    if proc and proc.poll() is None:
        proc.terminate()
        try: proc.wait(timeout=5)
        except subprocess.TimeoutExpired: proc.kill()


def freefall_inspect_screen(task,model="qwen3.5:0.8b"):
    """Fresh full-desktop visual inspection through Freefall; no input injection."""
    if not isinstance(task,str) or not task.strip() or len(task)>800:
        raise ValueError("Instrução visual inválida (1–800 caracteres)")
    if model not in ("qwen3.5:0.8b","qwen3.5:2b"):
        raise ValueError("Modelo visual não permitido")
    root=Path(__file__).resolve().parents[1]
    source=root/"research"/"Freefall-Windows-v3.0.0"/"source"
    python=source/".venv"/"Scripts"/"python.exe"
    if not python.is_file():
        raise FileNotFoundError("Freefall local não está instalado")
    observer=root/"scripts"/"freefall_observe.py"
    if not observer.is_file():
        raise FileNotFoundError("Observador visual do Freefall não está instalado")
    command=[str(python),str(observer),"--task",task.strip(),"--model",model]
    owned_ollama=_ensure_ollama()
    try:
        try:
            result=subprocess.run(command,cwd=str(source),capture_output=True,text=True,
                encoding="utf-8",errors="replace",timeout=150,
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("Observação visual excedeu 150 segundos; nenhuma ação foi executada") from exc
    finally:
        _stop_owned_ollama(owned_ollama)
    output=(result.stdout or "").strip()
    if result.returncode!=0:
        detail=(result.stderr or output or "sem diagnóstico")[-1200:]
        raise RuntimeError("Observação visual falhou: "+detail)
    try:
        evidence=json.loads(output)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Observador visual retornou um resultado inválido") from exc
    if evidence.get("mode")!="observe-only" or evidence.get("injection") is not False or not evidence.get("answer"):
        raise RuntimeError("Observação visual não passou na validação de segurança")
    return evidence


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
    def snapshot(tool,path):
        from .completion import digest
        target=resolve(path)
        before=target.lstat()
        if tool=="list_files":
            data=list_dir(path)
            if data["truncated"] or not stat.S_ISDIR(before.st_mode): raise ValueError()
            value=sorted(data["entries"])
        else:
            value=read_text(path)["text"]
        def stamp(info):
            return (info.st_dev,info.st_ino,info.st_mtime_ns,info.st_size)
        if stamp(before)!=stamp(target.lstat()): raise ValueError("Recurso mudou")
        return dict(identity=digest(stamp(before)),hash=digest(value),size=len(value))
    r = Registry()
    r.snapshot = snapshot
    r.memory = memory
    r.add(Tool("local_time","Consulta a data e a hora local reais.",{},lambda:{"time":datetime.now().astimezone().isoformat(timespec="seconds")}))
    r.add(Tool("system_info","Consulta sistema, arquitetura, RAM livre e espaço do disco C.",{},system_info))
    r.add(Tool("list_files","Descobre arquivos. Liste a raiz e use read_text para obter o conteúdo.",{"path":"Use . por padrão ou nome da subpasta."},list_dir))
    r.add(Tool("read_text","Lê texto local no workspace autorizado, até 8 KiB.",{"path":"Nome exato relativo ao workspace. Exemplo: dados.txt, sem prefixo JARVIS ou workspace. Se incerto, use list_files."},read_text))
    r.add(Tool("search_memory","Recupera memórias explícitas do proprietário.",{"query":"Termos para recuperar."},memory.search))
    if apps:
        from .panel import launch
        r.add(Tool("launch_app","Abre apenas o painel de teste do JARVIS e verifica a janela.",
                   {"app":"Valor permitido: painel"},launch),effect=True)
    return r
