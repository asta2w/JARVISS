import unittest
from threading import Event
from unittest.mock import Mock
from jarvis.memory import Memory
from jarvis.tools import build_registry
from jarvis.skills import install
from jarvis.server import ROOT


class MemoryDialogue(unittest.TestCase):
    def setUp(self):
        m=self.m=Memory(":memory:")
        self.addCleanup(m.close)
        self.id=str(m.remember("personal","Prefiro azul"))
        self.confirm=Mock(return_value=True)
        self.r=install(build_registry(ROOT,m),ROOT,m,self.confirm,Event())

    def edit(self,operation="excluir",text=""):
        return self.r.invoke("revise_memory",dict(memory_id=self.id,operation=operation,text=text))["ok"]

    def search(self):
        self.assertTrue(self.r.invoke("search_memory",dict(query="azul"))["ok"])

    def test_guard(self):
        self.assertFalse(self.edit())
        self.search()
        self.assertFalse(self.edit("excluir","novo"))
        self.confirm.assert_not_called()
        self.search()
        self.confirm.return_value=False
        self.assertFalse(self.edit())
        self.assertTrue(self.m.search("azul"))

    def test_correct(self):
        self.search()
        self.assertTrue(self.edit("corrigir","Prefiro verde"))
        self.assertIn("Prefiro azul",self.confirm.call_args.args[0])
        self.assertIn("Prefiro verde",self.confirm.call_args.args[0])
        self.assertFalse(self.m.search("azul"))
        self.assertTrue(self.m.search("verde"))
        self.assertFalse(self.edit())

    def test_delete(self):
        self.search()
        self.assertTrue(self.edit())
        self.assertEqual(self.m.export(),[])
        self.assertTrue(self.r.private)

    def test_changed_during_confirmation(self):
        self.search()
        self.confirm.side_effect=lambda _:self.m.remember("personal","Outro",int(self.id))
        self.assertFalse(self.edit())
        self.assertEqual(len(self.m.export()),2)
