import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from jarvis.core import Agent
from jarvis.memory import Memory
from jarvis.server import STATE
from jarvis.skills import install
from jarvis.tools import build_registry


class Script:
    def __init__(self,steps):
        self.steps=iter(steps)
        self.inputs=[]

    def complete(self,messages,tools):
        self.inputs.append(messages[-1])
        step=next(self.steps)
        if not step: return {"role":"assistant","content":"fim"}
        name,args=step
        return {"role":"assistant","content":"","tool_calls":[{
            "type":"function","id":"call"+str(len(self.inputs)),
            "function":{"name":name,"arguments":json.dumps(args)}}]}


class Replan(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory(dir=STATE/"tmp")
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.file=self.root/"plan.db"
        self.m=Memory(self.file)
        self.addCleanup(self.m.close)
        self.plan=self.m.create_plan("Avaliar opções",[dict(title="Ler índice",tool="list_files",resource=".",criterion="member",expected="plan.db"),"Ler fonte"])
        self.id=self.plan["id"]
        self.stop=Event()
        self.reg=install(build_registry(self.root,self.m),self.root,self.m,lambda text:True,self.stop)
        self.get=("get_plan",{"plan_id":self.id})
        self.revise=("revise_plan",dict(plan_id=self.id,remaining_json=json.dumps([dict(title="Listar alternativas",tool="list_files",resource=".",criterion="member",expected="plan.db")]),reason="Fonte ausente"))
        self.fail=("read_text",{"path":"ausente.txt"})

    def mark(self,index):
        return "update_plan",dict(plan_id=self.id,step_index=str(index),status="completed",note_text="Consulta verificada")

    def test_replan_resume(self):
        model=Script([self.get,("list_files",{"path":"."}),self.mark(0),self.fail,
                      self.revise,("list_files",{"path":"."}),self.mark(1),None])
        result=Agent(model,self.reg,max_steps=4).run("continue")
        self.assertEqual(result["status"],"answered")
        self.assertEqual(json.loads(model.inputs[4]["content"])["retomada"]["etapa"],1)
        other=Memory(self.file)
        self.addCleanup(other.close)
        plan=other.get_plan(self.id)
        self.assertEqual(plan["revision"],1)
        self.assertEqual(plan["status"],"completed")
        self.assertEqual(plan["steps"][0]["title"],"Ler índice")
        self.assertEqual(plan["steps"][1]["title"],"Listar alternativas")
        self.assertIn("Ler fonte",other.db.execute("SELECT previous FROM plan_revisions").fetchone()[0])

    def test_replan_does_not_reset_failure(self):
        result=Agent(Script([self.get,self.fail,self.revise,self.fail]),self.reg).run("teste")
        self.assertEqual(result["status"],"recovery_stopped")

    def test_revision_denied(self):
        reg=install(build_registry(self.root,self.m),self.root,self.m,lambda _:False,self.stop)
        result=Agent(Script([self.get,self.revise]),reg).run("teste")
        self.assertEqual(result["status"],"denied")
        self.assertEqual(self.m.get_plan(self.id),self.plan)

    def test_no_repeat_after_commit(self):
        self.m.revise_plan(self.plan,[dict(title="Nota",tool="save_note",resource="new",
            criterion="equals",expected="teste")],"Escrever",approved=True)
        note=("save_note",{"text":"teste"})
        result=Agent(Script([self.get,note,self.revise,note]),self.reg).run("teste")
        self.assertEqual(result["status"],"recovery_stopped")
        self.assertEqual(len(list(self.root.glob("nota-*"))),1)

    def test_stale_and_completed(self):
        self.reg.invoke(*self.get)
        self.reg.invoke("list_files",{"path":"."})
        current=self.reg.invoke(*self.mark(0))["evidence"]
        with self.assertRaises(ValueError): self.m.revise_plan(self.plan,["Novo"],"alterado",approved=True)
        with self.assertRaises(ValueError): self.m.update_plan(self.id,0,"pending")
        with self.assertRaises(PermissionError): self.m.revise_plan(current,["Novo"],"teste")
        for bad in ([],["LER ÍNDICE"],["Ler fonte"],["x","X"],["x"]*12):
            with self.assertRaises(ValueError):
                self.m.revise_plan(current,bad,"teste",approved=True)
        self.assertEqual(self.m.get_plan(self.id),current)

    def test_cancel_during_review(self):
        def stop(prompt):
            self.stop.set()
            return True
        reg=install(build_registry(self.root,self.m),self.root,self.m,stop,self.stop)
        Agent(Script([self.get,self.revise]),reg).run("teste",cancel=self.stop)
        self.assertEqual(self.m.get_plan(self.id),self.plan)

    def test_unsupported_completion(self):
        model=Script([self.get,self.mark(0),None])
        result=Agent(model,self.reg).run("continue")
        self.assertEqual(result["status"],"unconfirmed")
        self.assertEqual(result["delivery"],"unconfirmed")
        self.assertNotEqual(result["answer"],"fim")

    def test_budget(self):
        result=Agent(Script([self.get,("local_time",{}),("system_info",{})]),self.reg,max_steps=2).run("teste")
        self.assertEqual(result["status"],"budget_exhausted")
