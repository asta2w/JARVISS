import unittest
import json
from threading import Event
from tempfile import TemporaryDirectory
from pathlib import Path
from benchmarks.m1_shadow import run
from jarvis.server import ROOT
from jarvis.memory import Memory
from jarvis.skills import install
from jarvis.tools import build_registry
from jarvis.core import Agent


class Proof(unittest.TestCase):
    def test_paired(self):
        rows = run()["steps"]
        self.assertEqual([r["accepted"] for r in rows],[False,False,True,False,False,False,True])

    def test_scope(self):
        with TemporaryDirectory(dir=ROOT/"work") as folder:
            m=Memory(":memory:")
            self.addCleanup(m.close)
            root=Path(folder)
            r=install(build_registry(root,m),root,m,lambda _:True,Event())
            start=r.invoke("start_plan", dict(goal="Teste",steps_json=json.dumps([
                {"title":"Gravar","tool":"save_note","resource":"new","criterion":"equals","expected":"sintético"},"Validar"])))
            ident=start["evidence"]["id"]
            args=dict(plan_id=ident,step_index="0",status="completed",note_text="Fiz")
            r.invoke("list_files",{"path":"."})
            self.assertFalse(r.invoke("update_plan",args)["ok"])
            r.invoke("save_note",{"text":"sintético"})
            step=r.invoke("update_plan",args)["evidence"]["steps"][0]
            self.assertEqual(step["receipt"]["kind"],"effect")
            self.assertEqual(step["receipt"]["tool"],"save_note")
            self.assertFalse(r.invoke("update_plan",dict(args,step_index="1"))["ok"])

    def test_chat(self):
        class Talk:
            calls=0
            def complete(self,messages,tools):
                self.calls+=1
                return {"role":"assistant","content":"Vamos discutir."}
        engine=Talk()
        from jarvis.tools import Registry
        agent=Agent(engine,Registry())
        for text in ("Oi", "Será que pensar é agir?", "Criei um arquivo!"):
            reply=agent.run(text)
            self.assertEqual(reply["status"],"answered")
            self.assertEqual(reply["delivery"],"not_assessed")
            self.assertEqual(reply["evidence_counts"],dict(reads=0,effects=0,failures=0))
        self.assertEqual(engine.calls,3)
