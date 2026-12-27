import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import patch, Mock
from contextlib import nullcontext
from jarvis.procedures import catalog, decide, install_routines, sandbox, record, identity
from jarvis.session import Session
from jarvis.memory import Memory
from jarvis.tools import build_registry
from jarvis.server import STATE


class Procedures(unittest.TestCase):
    def setUp(self):
        self.m=Memory(":memory:")
        self.addCleanup(self.m.close)
        self.stop=Event()
        self.steps=["list_files","read_text"]
        self.key=identity(self.steps)
        self.name="routine_"+self.key
        self.result=dict(status="answered",trace=[dict(tool=n,event="tool_end",ok=True) for n in self.steps])
        tmp=TemporaryDirectory(dir=STATE)
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        (root/"a.txt").write_text("123")
        self.reg=build_registry(root,self.m)

    def observe(self):
        for n in ("a","b"): record(self.m,n,self.result,self.steps)

    def activate(self):
        self.observe()
        decide(self.m,self.key,"pending","active",approved=True)
        install_routines(self.reg,self.m,self.stop)

    def test_threshold_approval(self):
        for _ in range(2): record(self.m,"a",self.result,self.steps)
        self.assertFalse(list(catalog(self.m)))
        self.observe()
        with self.assertRaises(PermissionError): decide(self.m,self.key,"pending","active")
        install_routines(self.reg,self.m,self.stop)
        self.assertNotIn(self.name,self.reg.entries)

    def test_scope_rollback(self):
        self.activate()
        args={"s1_path":".","s2_path":"a.txt"}
        self.assertEqual(self.reg.invoke(self.name,args)["evidence"][1]["result"]["text"],"123")
        self.assertFalse(self.reg.invoke(self.name,dict(args,s2_path="../a.txt"))["ok"])
        self.assertFalse(self.reg.invoke(self.name,dict(args,x="x"))["ok"])
        decide(self.m,self.key,"active","disabled",approved=True)
        self.assertFalse(self.reg.invoke(self.name,args)["ok"])

    def test_window(self):
        self.activate()
        self.reg.observe="inspect_window"
        self.assertFalse(self.reg.invoke(self.name,{"s1_path":".","s2_path":"a.txt"})["ok"])

    def test_effects_rejected(self):
        for steps in (["local_time","save_note"],["local_time","change_control"],["list_files"]*2,["system_info"]):
            with self.assertRaises(ValueError): sandbox(steps)
        self.activate()
        self.reg.effects.add("read_text")
        self.assertFalse(self.reg.invoke(self.name,{"s1_path":".","s2_path":"a.txt"})["ok"])

    def test_cancel(self):
        self.activate()
        self.stop.set()
        self.assertFalse(self.reg.invoke(self.name,{"s1_path":".","s2_path":"a.txt"})["ok"])

    def test_failure_invalidates_entire_turn(self):
        self.result["trace"][1]["ok"]=False
        self.observe()
        self.result["trace"][1]["ok"]=True
        self.result["status"]="denied"
        self.observe()
        self.assertFalse(self.m.db.execute("SELECT * FROM routines").fetchall())

    def test_untrusted_steps(self):
        self.activate()
        self.m.db.execute("UPDATE routines SET steps=?",('["save_note","local_time"]',))
        self.assertFalse(list(catalog(self.m)))

    def test_session_learns_only_signatures(self):
        s=Session()
        def response(messages,tools):
            if messages[-1]["role"]=="tool": return {"role":"assistant","content":"ok"}
            calls=[dict(id=str(i),type="function",function=dict(name=n,arguments="{}"))
                   for i,n in enumerate(["local_time","system_info"])]
            return {"role":"assistant","content":"","tool_calls":calls}
        class Engine:
            complete=staticmethod(response)
        s.server.start=Mock(return_value=Engine())
        s.server.load_ms=0
        with patch("jarvis.session.storage",side_effect=lambda:nullcontext(self.m)):
            for _ in range(2):
                result=s.run("privadoXYZ",lambda _:None,self.stop,approve=lambda _:False)
                self.assertEqual(result["status"],"answered")
        self.assertEqual(list(catalog(self.m))[0]["steps"],["local_time","system_info"])
        self.assertNotIn("privadoXYZ",str(self.m.db.execute("SELECT * FROM routines").fetchall()))
