import json, tempfile, unittest
from pathlib import Path
from threading import Event
from jarvis.engine import LocalEngine
from jarvis.memory import Memory
from jarvis.tools import build_registry
from jarvis.core import Agent

def call(name,args):
    return {"role":"assistant","content":None,"tool_calls":[{"id":"c1","type":"function","function":{"name":name,"arguments":json.dumps(args)}}]}
def answer(text="feito"): return {"role":"assistant","content":text}
class Scripted:
    def __init__(self,*msgs): self.msgs=iter(msgs); self.inputs=[]
    def complete(self,messages,tools):
        self.inputs.append(messages.copy()); return next(self.msgs)

class CoreTests(unittest.TestCase):
    def setUp(self):
        folder=Path("state/tmp")
        folder.mkdir(exist_ok=True,parents=True)
        self.tmp=tempfile.TemporaryDirectory(dir=folder.absolute())
        self.root=Path(self.tmp.name)
        self.m=Memory(self.root/"memory.db")
        self.w=self.root/"workspace"; self.w.mkdir()
        (self.w/"test.txt").write_text("prova",encoding="utf-8")
        self.r=build_registry(self.w,self.m)
    def tearDown(self): self.m.close(); self.tmp.cleanup()
    def test_missing_subpath_is_not_proof_of_missing_file(self):
        result=self.r.invoke("read_text",{"path":"JARVIS/test.txt"})
        self.assertFalse(result["ok"])
        self.assertIn("list_files",result["error"])
        self.assertNotIn("prova",str(result))
        listing=self.r.invoke("list_files",{"path":"."})
        self.assertEqual(listing["evidence"]["entries"],["test.txt"])
        self.assertTrue(self.r.invoke("read_text",{"path":"test.txt"})["ok"])

    def test_read_chain(self):
        e=Scripted(call("read_text",{"path":"test.txt"}),answer())
        r=Agent(e,self.r).run("leia")
        self.assertEqual(r["status"],"answered")
        self.assertEqual(json.loads(e.inputs[1][-1]["content"])["evidence"]["text"],"prova")
    def test_traversal(self): self.assertFalse(self.r.invoke("read_text",{"path":"../memory.db"})["ok"])
    def test_unknown(self): self.assertFalse(self.r.invoke("shell",{})["ok"])
    def test_wrong_args(self): self.assertFalse(self.r.invoke("read_text",{"path":4})["ok"])
    def test_extra_args(self): self.assertFalse(self.r.invoke("local_time",{"unexpected":"x"})["ok"])
    def test_missing_file(self): self.assertFalse(self.r.invoke("read_text",{"path":"no.txt"})["ok"])
    def test_absolute_path(self): self.assertFalse(self.r.invoke("read_text",{"path":str(self.w/"test.txt")})["ok"])
    def test_symlink(self):
        try: (self.w/"link.txt").symlink_to(self.root/"memory.db")
        except OSError: self.skipTest("symlink indisponível")
        self.assertFalse(self.r.invoke("read_text",{"path":"link.txt"})["ok"])
    def test_memory_revision(self):
        a=self.m.remember("personal","prefiro café")
        b=self.m.remember("personal","prefiro chá",a)
        self.assertEqual([r["id"] for r in self.m.search("prefiro")],[b])
        self.assertEqual(len(self.m.export()),2)
        self.m.forget(b)
        self.assertEqual(self.m.search("prefiro"),[])
    def test_cancel(self):
        c=Event(); c.set()
        self.assertEqual(Agent(Scripted(),self.r).run("teste",cancel=c)["status"],"cancelled")
    def test_recovery_allows_alternative_tool(self):
        e=Scripted(call("read_text",{"path":"no.txt"}),call("local_time",{}),answer("horário consultado"))
        result=Agent(e,self.r).run("consulte")
        self.assertEqual(result["status"],"answered")
        self.assertEqual(sum(1 for event in result["trace"] if event["event"]=="tool_end"),2)
    def test_recovery_stops_identical_failed_call(self):
        failed=call("read_text",{"path":"no.txt"})
        e=Scripted(failed,failed)
        result=Agent(e,self.r).run("leia")
        self.assertEqual(result["status"],"recovery_stopped")
        self.assertEqual(sum(1 for event in result["trace"] if event["event"]=="tool_end"),1)
    def test_budget(self):
        e=Scripted(call("local_time",{}),call("local_time",{}))
        self.assertEqual(Agent(e,self.r,max_steps=2).run("teste")["status"],"budget_exhausted")
    def test_no_cloud(self):
        for url in ("https://127.0.0.1","http://example.com","http://127.0.0.1@example.com"):
            with self.assertRaises(ValueError): LocalEngine(url)
    def test_complete_turns(self):
        e=Scripted(call("local_time",{}),answer(),answer())
        a=Agent(e,self.r,max_history_chars=1)
        a.run("primeiro"); a.run("segundo")
        self.assertEqual([m["role"] for m in e.inputs[-1]],["system","user"])
    def test_app_off_default(self): self.assertNotIn("launch_app",self.r.entries)
    def test_invalid_call_id(self):
        msg=call("local_time",{}); msg["tool_calls"][0]["id"]=""
        self.assertEqual(Agent(Scripted(msg),self.r).run("x")["status"],"invalid")
if __name__=="__main__": unittest.main()
