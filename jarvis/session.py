from contextlib import contextmanager
import time
import uuid
import base64
from .server import checked, STATE, Server
from .core import Agent
from .memory import Memory
from .tools import build_registry
from .panel import shutdown


@contextmanager
def storage():
    checked(STATE).mkdir(exist_ok=True)
    mem = Memory(checked(STATE/"memory.db"))
    try:
        yield mem
    finally:
        mem.close()


class Session:
    def __init__(self):
        self.server = Server()
        self.history = []
        self.last = 0

    def run(self, text, emit, cancel, panel=False, *, model="4B", window=None, png=None, approve=None):
        ident = uuid.uuid4().hex
        with storage() as mem:
            mem.task(ident, "running")
            status = "failed"
            try:
                folder = checked(STATE/"workspace")
                folder.mkdir(exist_ok=True)
                if (model,bool(png)) != (self.server.model,self.server.vision):
                    self.server.close()
                    self.server=Server(model=model,vision=bool(png))
                if self.server.proc is None:
                    emit({"event":"loading"})
                engine = self.server.start(cancel)
                registry=build_registry(folder,mem,panel)
                if window:
                    from .tools import Registry
                    registry=Registry()
                if approve is not None:
                    from .skills import install
                    install(registry,folder,mem,approve,cancel,window)
                if png:
                    from .tools import Registry
                    registry=Registry()  # Imagem avulsa é uma consulta somente leitura.
                agent = Agent(engine, registry)
                agent.history = self.history
                def update(event):
                    if event["event"] == "tool_start":
                        mem.task(ident, "executing")
                    emit(event)
                image=base64.b64encode(png).decode() if png else None
                result = agent.run(text,update,cancel,image=image)
                status = result["status"]
                return result
            except (InterruptedError, KeyboardInterrupt):
                status = "cancelled"
                return {"status":status, "answer":"Tarefa interrompida.", "trace":[]}
            finally:
                mem.task(ident,status)
                self.last = time.monotonic()
                if status not in ("answered","denied") or png:
                    self.server.close()

    def close(self):
        self.server.close()
        shutdown()
        self.history.clear()
