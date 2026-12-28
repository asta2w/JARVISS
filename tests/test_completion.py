import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import patch

from jarvis.server import ROOT
from jarvis.memory import Memory,plan_step
from jarvis.skills import install
from jarvis.tools import build_registry


def contract():
    return dict(title="Conferir lote",tool="read_text",resource="a.txt",
                criterion="contains",expected="L-525")


class CompletionTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory(dir=ROOT/"work")
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)
        self.m=Memory(":memory:")
        self.addCleanup(self.m.close)
        self.a=self.folder/"a.txt"
        self.a.write_text("referência L-525",encoding="utf8")
        (self.folder/"b.txt").write_bytes(self.a.read_bytes())
        self.r=install(build_registry(self.folder,self.m),self.folder,self.m,lambda _:True,Event())
        self.p=self.m.create_plan("Conferir entrega",[contract(),dict(contract(),title="Revalidar")])
        self.ident=self.p["id"]
        self.r.invoke("get_plan",dict(plan_id=self.ident))

    def read(self,path="a.txt"):
        self.assertTrue(self.r.invoke("read_text",dict(path=path))["ok"])

    def finish(self,i=0):
        return self.r.invoke("update_plan",dict(plan_id=self.ident,status="completed",
                                               step_index=str(i),note_text="Verificação"))

    def test_irrelevant(self):
        self.read("b.txt")
        self.assertFalse(self.finish()["ok"])
        self.r.invoke("list_files",dict(path="."))
        self.assertFalse(self.finish()["ok"])
        self.a.write_text("outro lote")
        self.read()
        self.assertFalse(self.finish()["ok"])

    def test_change(self):
        self.read()
        self.a.write_text("outro texto L-525")
        self.assertFalse(self.finish()["ok"])
        self.read()
        self.a.unlink()
        self.assertFalse(self.finish()["ok"])

    def test_expired(self):
        self.read()
        ticket=self.r.evidence.ticket
        with patch("jarvis.completion.time.monotonic",return_value=ticket.issued+61):
            self.assertFalse(self.finish()["ok"])

    def test_revision(self):
        self.read()
        old=self.r.evidence.ticket
        new=self.r.invoke("revise_plan",dict(plan_id=self.ident,
            remaining_json=json.dumps([dict(contract(),expected="referência")]),reason="nova regra"))
        self.assertTrue(new["ok"])
        self.r.evidence.ticket=old
        self.assertFalse(self.finish()["ok"])
        self.read()
        self.assertEqual(self.finish()["evidence"]["steps"][0]["receipt"]["revision"],1)

    def test_once(self):
        self.read()
        old=self.r.evidence.ticket
        self.assertTrue(self.finish()["ok"])
        self.r.evidence.ticket=old
        self.assertFalse(self.finish(1)["ok"])
        self.read()
        steps=self.finish(1)["evidence"]["steps"]
        self.assertNotEqual(steps[0]["receipt"]["uid"],steps[1]["receipt"]["uid"])
        self.assertEqual(self.m.db.execute("SELECT COUNT(*) FROM consumed_receipts").fetchone()[0],2)
        self.assertNotIn("referência",str(steps[0]["receipt"]))

    def test_precondition_and_forgery(self):
        with self.assertRaises(ValueError): plan_step(dict(contract(),resource="../x"))
        with self.assertRaises(ValueError): plan_step(dict(contract(),criterion="noop"))
        self.read()
        with self.assertRaises(ValueError):
            self.m.update_plan(self.ident,0,"completed","ok",receipt=self.r.evidence.ticket)
        self.assertTrue(self.finish()["ok"])

    def test_change_during_read(self):
        entry=self.r.entries["read_text"]
        original=entry.run
        def swap(path):
            self.a.write_text("revisado L-525")
            return original(path)
        entry.run=swap
        self.read()
        self.assertFalse(self.finish()["ok"])

    def test_no_wrong_write_or_replay(self):
        step=dict(title="Nota",tool="save_note",resource="new",criterion="equals",expected="certo")
        self.m.revise_plan(self.p,[step],"novo pedido",approved=True)
        self.r.invoke("get_plan",dict(plan_id=self.ident))
        self.assertFalse(self.r.invoke("save_note",dict(text="errado"))["ok"])
        self.assertFalse(list(self.folder.glob("nota-*")))
        self.assertTrue(self.r.invoke("save_note",dict(text="certo"))["ok"])
        new=install(build_registry(self.folder,self.m),self.folder,self.m,lambda _:False,Event())
        new.invoke("get_plan",dict(plan_id=self.ident))
        self.assertTrue(new.invoke("save_note",dict(text="certo"))["evidence"]["retomada"])
        files=list(self.folder.glob("nota-*"))
        self.assertEqual(len(files),1)
        files[0].write_text("mudou")
        self.assertFalse(new.invoke("save_note",dict(text="certo"))["ok"])
        self.assertEqual(len(list(self.folder.glob("nota-*"))),1)
