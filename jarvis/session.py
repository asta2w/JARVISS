from contextlib import contextmanager
import time
import uuid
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

    def run(self, text, emit, cancel, panel=False):
        ident = uuid.uuid4().hex
        with storage() as mem:
            mem.task(ident, "running")
            status = "failed"
            try:
                folder = checked(STATE/"workspace")
                folder.mkdir(exist_ok=True)
                if self.server.proc is None:
                    emit({"event":"loading"})
                engine = self.server.start(cancel)
                agent = Agent(engine, build_registry(folder,mem,panel))
                agent.history = self.history
                def update(event):
                    if event["event"] == "tool_start":
                        mem.task(ident, "executing")
                    emit(event)
                result = agent.run(text,update,cancel)
                status = result["status"]
                return result
            except (InterruptedError, KeyboardInterrupt):
                status = "cancelled"
                return {"status":status, "answer":"Tarefa interrompida."}
            finally:
                mem.task(ident,status)
                self.last = time.monotonic()
                if status != "answered":
                    self.server.close()

    def close(self):
        self.server.close()
        shutdown()
        self.history.clear()
