from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from jarvis.memory import Memory
from jarvis.server import ROOT


def item(title,**kwargs):
    return dict(title=title,tool="read_text",**kwargs)


class ScopeTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory(dir=ROOT/"work")
        self.addCleanup(tmp.cleanup)
        self.file=Path(tmp.name)/"test.db"
        self.m=m=Memory(self.file)
        self.addCleanup(m.close)
        self.a=m.remember("personal","Praia coral")
        self.b=m.remember("personal","Praia azul")

    def test_partial_and_derived(self):
        self.m.search("praia")
        a=self.m.create_plan("Estudo",[item("frio",sources=[self.b]),item("quente",sources=[self.a]),
                                     item("mistura",depends_on=[0,1]),item("resumo",depends_on=[2])])
        with closing(Memory(self.file)) as other:
            other.remember("personal","Nova seleção",supersedes=self.a)
            current=other.get_plan(a["id"])
            self.assertEqual(current["steps"][0],a["steps"][0])
            self.assertEqual([s.get("revoked",False) for s in current["steps"]],[False,True,True,True])
            self.assertNotIn("quente",str(current))
            self.assertEqual(current["status"],"blocked")

    def test_isolated_and_resumed(self):
        m=self.m
        m.search("praia")
        a=m.create_plan("A",[item("consulta",sources=[self.a])])
        m.search("praia")
        b=m.create_plan("B",[item("independente",sources=[self.b])])
        m.get_plan(a["id"])
        m.list_plans()
        m.search("coral")
        c=m.create_plan("C",["nova tarefa"])
        m.update_plan(b["id"],0,"in_progress")
        m.forget(self.a)
        with closing(Memory(self.file)) as other:
            self.assertEqual({r["id"] for r in other.list_plans()},{b["id"],c["id"]})
            self.assertEqual(other.get_plan(b["id"])["steps"][0]["status"],"in_progress")

    def test_stale_lookup_and_cycle(self):
        self.m.search("coral")
        self.m.search("azul")
        with self.assertRaises(ValueError): self.m.create_plan("A",[item("x",sources=[self.a])])
        with self.assertRaises(ValueError): self.m.create_plan("B",[item("x",depends_on=[0])])
        self.assertFalse(self.m.list_plans())

    def test_revision_detaches_removed_sources(self):
        self.m.search("coral")
        a=self.m.create_plan("A",[item("x",sources=[self.a])])
        revised=self.m.revise_plan(a,["outra etapa"],"mudança",approved=True)
        self.m.forget(self.a)
        self.assertEqual(self.m.get_plan(a["id"]),revised)

    def test_legacy_literal(self):
        p=self.m.create_plan("Antigo",["Usar PRAIA  CORAL","Conferir orçamento"])
        self.m.remember("personal","Outra praia",self.a)
        current=self.m.get_plan(p["id"])
        self.assertTrue(current["steps"][0]["revoked"])
        self.assertEqual(current["steps"][1],p["steps"][1])
