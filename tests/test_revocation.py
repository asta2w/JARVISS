from contextlib import closing
from pathlib import Path
from threading import Event
from tempfile import TemporaryDirectory
from unittest.mock import patch, Mock
import json
import unittest

from jarvis.memory import Memory
from jarvis.session import Session
from jarvis.server import ROOT
from benchmarks.cognitive_audit import run, Script


def call(name, **args):
    return {"content":"", "tool_calls":[dict(type="function",id=name,
            function=dict(name=name,arguments=json.dumps(args)))]}


class Revocation(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory(dir=ROOT/"work")
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.file=self.root/"memory.db"
        self.mem=Memory(self.file)
        self.addCleanup(self.mem.close)
        self.marker="CALCITA-993"
        self.ident=self.mem.remember("personal", self.marker)

    def test_audit(self):
        self.assertEqual(run()["revocation"],dict(before=True,db_hits_after=0,
                                               in_next_prompt=False,after_clear=False))

    def test_session(self):
        s=Session()
        s.server.load_ms=0
        s.navigation["x"]=self.marker
        s.provisional["tom"]="formal"
        s.server.close=Mock()
        engine=Script(call("search_memory",query="calcita"),
                      call("revise_memory",memory_id=str(self.ident),operation="excluir",text=""))
        events=[]
        with patch("jarvis.session.STATE",self.root),patch.object(s.server,"start",return_value=engine):
            reply=s.run("Excluir",events.append,Event(),approve=lambda _:True)
            self.assertEqual(reply["answer"],"Memória excluída.")
            self.assertFalse(s.history or s.provisional or s.navigation)
            s.server.close.assert_called_once()
            self.assertIn({"event":"context_revoked"},events)
            s.run("Olá",events.append,Event())
            self.assertNotIn(self.marker, engine.input)
            self.assertFalse(self.mem.search("calcita"))

    def test_reopen(self):
        independent=self.mem.create_plan("A",["outro"])
        self.mem.search("calcita")
        linked=self.mem.create_plan("Uma paráfrase",[dict(title="continuar",tool="read_text",sources=[self.ident])])
        with closing(Memory(self.file)) as other:
            other.forget(self.ident)
            other.remember("personal","Novo dado")
            self.assertEqual([x["id"] for x in other.list_plans()],[independent["id"]])
            with self.assertRaises(ValueError): other.get_plan(linked["id"])

    def test_external_change(self):
        s=Session()
        s.server.load_ms=0
        s.server.close=Mock()
        with patch("jarvis.session.STATE",self.root),patch.object(s.server,"start",return_value=Script()):
            s.run("Exemplo "+self.marker,lambda e:None,Event())
            self.mem.forget(self.ident)
            engine=Script()
            s.server.start.return_value=engine
            s.run("Continue",lambda e:None,Event())
            self.assertNotIn(self.marker,engine.input)
            s.server.close.assert_called_once()

    def test_legacy_note(self):
        p=self.mem.create_plan("Tarefa",["Item"])
        self.mem.update_plan(p["id"],0,"blocked","Lembrete "+self.marker)
        self.mem.forget(self.ident)
        self.assertFalse(self.mem.list_plans())
