"""Processo efêmero do projeto. O arquivo de pesos do Ollama é somente leitura."""
import ctypes
import http.client
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import stat
import subprocess
import sys
import time
from threading import Event

from .engine import LocalEngine

BUNDLE = Path(__file__).absolute().parents[1]
ROOT = Path(sys.executable).parent if getattr(sys,"frozen",False) else BUNDLE
STATE = ROOT / "state"
BUILD = "b13721"
SHA = "a9d0a3e1d8c91732a3812becd31f8d4a8ff57414903f226306069f0437e2ac50"
MODEL = Path.home() / ".ollama" / "models" / "blobs" / ("sha256-" + SHA)
WEIGHTS = {
    "4B": (MODEL, 2648593216, "e56a899b1540860385465756dd308c84417410b94dbc1c380adffd20a921ca60", 675569120),
    "2B": (MODEL.with_name("sha256-e8bf47d40c5ba68baf8f3e503ee36710da6e8641cb0a670a508cff5b3f0cfbf7"), 2012012448,
           "5ddf560e34046fd958b2576324f2a9b57d70f297afe6526958d60a23f3bfc20b", 671372768)
}
PS = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
HIDDEN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def checked(path):
    path = Path(path)
    if not path.is_absolute() or path.drive.upper() != "C:" or ".." in path.parts:
        raise ValueError("Caminho local inválido")
    for parent in [*reversed(path.parents), path]:
        try:
            info = parent.lstat()
        except FileNotFoundError:
            break
        if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Link ou junção bloqueada")
    return path


def resources():
    script = """
    $ErrorActionPreference='Stop'
    $used=(Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUAdapterMemory | Measure-Object DedicatedUsage -Sum).Sum
    if ($null -eq $used){throw 'GPU'}
    $busy=@(Get-Process -Name 'llama-server','llama-bench','ollama','ollama_llama_server' -ErrorAction SilentlyContinue).Count
    @{vram=[long]$used; ram=[long](Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024; engines=$busy} | ConvertTo-Json -Compress
    """
    out = subprocess.check_output([PS, "-NoProfile", "-NonInteractive", "-Command", script],
                                  creationflags=HIDDEN, timeout=12, stderr=subprocess.DEVNULL)
    return dict(json.loads(out), disk=shutil.disk_usage(ROOT).free)


def guard(s):
    if s["engines"]:
        raise RuntimeError("Outro motor de IA está aberto. Nada foi encerrado.")
    if s["ram"] < 5 * 1024**3 or s["vram"] > 3.5 * 1024**3:
        raise RuntimeError("Pouca margem de RAM ou VRAM. Tente novamente quando houver folga.")
    if s["disk"] < 10 * 1024**3:
        raise RuntimeError("Reserva do C abaixo de 10 GiB.")


def job_handle(proc):
    # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE. O handle pertence só ao processo pai.
    from ctypes import wintypes as w
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = w.HANDLE
    job = w.HANDLE(kernel.CreateJobObjectW(None, None))
    if not job:
        raise ctypes.WinError(ctypes.get_last_error())
    info = ctypes.create_string_buffer(144 if ctypes.sizeof(w.HANDLE) == 8 else 112)
    ctypes.c_uint32.from_buffer(info, 16).value = 0x2000
    if not kernel.SetInformationJobObject(job, 9, info, len(info)) or not kernel.AssignProcessToJobObject(job, w.HANDLE(int(proc._handle))):
        error = ctypes.get_last_error()
        kernel.CloseHandle(job)
        raise ctypes.WinError(error)
    return job


def choose_model(snapshot,vision,installed):
    """Roteamento a frio. installed mapeia modelo disponível para presença do projetor."""
    guard(snapshot)
    candidates=[name for name in ("4B","2B") if name in installed and (not vision or installed[name])]
    if not candidates:
        raise RuntimeError("Não há modelo local compatível com o pedido. Nenhum download foi feito.")
    tight=snapshot["ram"]<6*1024**3 or snapshot["vram"]>3*1024**3
    if tight and "2B" in candidates: return "2B"
    return candidates[0]


def installed_models():
    result={}
    for name,(path,size,sha,expected) in WEIGHTS.items():
        if not checked(path).is_file() or path.stat().st_size!=size: continue
        projector=checked(path.with_name("sha256-"+sha))
        result[name]=projector.is_file() and projector.stat().st_size==expected
    return result


class Server:
    def __init__(self, ctx=8192, cache="f16", model="4B", vision=False):
        self.requested=model
        self.model, self.vision = model, vision
        self.auto_vision = vision is None
        self.proc = self.job = self.engine = None
        self.ctx, self.cache = ctx, cache

    def start(self, cancel=None):
        cancel = cancel or Event()
        if self.proc and self.proc.poll() is None:
            return self.engine
        self.close()
        binary = checked(ROOT / "runtime" / (BUILD + "-vulkan") / "llama-server.exe")
        if not binary.is_file():
            raise RuntimeError("Motor ausente. Execute python scripts/runtime.py")
        started = time.perf_counter()
        self.snapshot = resources()
        guard(self.snapshot)
        if self.requested=="auto":
            self.model=choose_model(self.snapshot,not self.auto_vision and self.vision,installed_models())
        model, size, sha, visual_size = WEIGHTS[self.model]
        projector = model.with_name("sha256-" + sha)
        if not checked(model).is_file() or model.stat().st_size != size:
            raise RuntimeError("Qwen3.5 esperado não encontrado no Ollama. Nenhum download foi feito.")
        if self.auto_vision:
            self.vision = (self.snapshot["vram"]<=3*1024**3 and self.snapshot["ram"]>=6*1024**3
                           and checked(projector).is_file() and projector.stat().st_size==visual_size)
        if self.vision:
            if not checked(projector).is_file() or projector.stat().st_size != visual_size:
                raise RuntimeError("Projetor visual local ausente")
            if self.snapshot["vram"] > 3*1024**3 or self.snapshot["ram"] < 6*1024**3:
                raise RuntimeError("Sem margem para visão. Use a leitura de controles.")
        if cancel.is_set():
            raise InterruptedError()
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        key = secrets.token_hex(32)
        env = {k: v for k,v in os.environ.items() if not k.upper().startswith(("LLAMA_", "GGML_"))}
        env["LLAMA_API_KEY"] = key
        args = [str(binary), "-m", str(model), "--alias", "qwen-local", "--offline",
                "--host", "127.0.0.1", "--port", str(port), "--no-webui", "--no-agent",
                "--no-slots", "--no-warmup", "--jinja", "--reasoning", "off", "-np", "1",
                "-ngl", "all", "-t", "6", "-c", str(self.ctx), "-ctk", self.cache, "-ctv", self.cache]
        args += ["--mmproj",str(projector)] if self.vision else ["--no-mmproj"]
        try:
            self.proc = subprocess.Popen(args, cwd=binary.parent, env=env, creationflags=HIDDEN,
                                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.job = job_handle(self.proc)
            while time.perf_counter() - started < 90:
                if self.proc.poll() is not None:
                    raise RuntimeError(f"Motor local encerrou com código {self.proc.returncode}.")
                if cancel.wait(.12):
                    raise InterruptedError()
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=.6)
                try:
                    conn.request("GET", "/v1/models", headers={"Authorization": "Bearer " + key})
                    reply = conn.getresponse()
                    if reply.status == 200 and any(x["id"] == "qwen-local" for x in json.loads(reply.read(65536))["data"]):
                        self.engine = LocalEngine(f"http://127.0.0.1:{port}", "qwen-local", key=key)
                        self.load_ms = round((time.perf_counter()-started)*1000)
                        return self.engine
                except (OSError, http.client.HTTPException):
                    pass
                finally:
                    conn.close()
            raise TimeoutError("Tempo esgotado ao carregar o Qwen.")
        except BaseException:
            self.close()
            raise

    def close(self):
        if self.proc is not None:
            if self.proc.poll() is None:
                self.proc.terminate()
            self.proc.wait(timeout=5)
            self.proc = self.engine = None
        if self.job:
            ctypes.windll.kernel32.CloseHandle(self.job)
            self.job = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
