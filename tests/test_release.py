import io
import json
from pathlib import Path
from threading import Event
import tempfile
import unittest
from unittest.mock import patch

from jarvis.core import Agent
from jarvis.engine import parse_stream
from jarvis.memory import Memory
from jarvis.server import guard, ROOT
from jarvis.skills import install
from jarvis.tools import build_registry,Registry
from jarvis.windows import Controls, Window, Apps


def packet(delta,reason=None):
    return b"data: "+json.dumps({"choices":[dict(delta=delta,finish_reason=reason)]}).encode()+b"\n"


class Engine:
    def __init__(self,*messages):
        self.messages=iter(messages)
        self.inputs=[]
    def complete(self,messages,tools):
        self.inputs.append(messages)
        return next(self.messages)


def call(name,**args):
    return {"role":"assistant","content":"","tool_calls":[{"id":"one","type":"function",
            "function":{"name":name,"arguments":json.dumps(args)}}]}


class Release(unittest.TestCase):
    def setUp(self):
        state=ROOT/"state"
        state.mkdir(exist_ok=True)
        tmp=tempfile.TemporaryDirectory(dir=state)
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.mem=Memory(self.root/"data.sqlite")
        self.addCleanup(self.mem.close)
        self.w=self.root/"workspace"
        self.w.mkdir()
        self.stop=Event()
        self.approved=False
        self.reg=install(build_registry(self.w,self.mem),self.w,self.mem,lambda _:self.approved,self.stop)

    def test_denied_write(self):
        e=Engine(call("save_note",text="Teste"),call("remember",text="Segredo"))
        self.assertEqual(Agent(e,self.reg).run("não autorizado")["status"],"denied")
        self.assertEqual(list(self.w.iterdir()),[])
        self.assertEqual(self.mem.export(),[])
        self.assertEqual(len(e.inputs),1)

    def test_note_roundtrip(self):
        self.approved=True
        name=self.reg.invoke("save_note",{"text":"Pôr do sol"})["evidence"]["arquivo"]
        self.assertEqual(self.reg.invoke("read_text",{"path":name})["evidence"]["text"],"Pôr do sol")

    def test_memory_diacritics(self):
        self.approved=True
        self.assertTrue(self.reg.invoke("remember",{"text":"Minha cor é carvão."})["ok"])
        self.assertEqual(self.mem.search("carvao")[0]["text"],"Minha cor é carvão.")

    def test_memory_relevance_prefers_specific_phrase(self):
        self.mem.remember("personal","Chá aparece em uma lista de bebidas comuns.")
        self.mem.remember("personal","Minha bebida favorita é chá.")
        results=self.mem.search("qual é minha bebida favorita")
        self.assertEqual(results[0]["text"],"Minha bebida favorita é chá.")
        self.assertEqual(self.mem.search("bebida favorita")[0]["text"],"Minha bebida favorita é chá.")
        self.assertEqual(self.mem.search("de a o que"),[])

    def test_no_write_after_cancel(self):
        self.stop.set()
        self.approved=True
        self.assertFalse(self.reg.invoke("save_note",{"text":"Não gravar"})["ok"])
        self.assertEqual(list(self.w.iterdir()),[])

    def test_recover_once(self):
        self.mem.task("abc","executing")
        self.assertEqual(self.mem.recover(),1)
        self.assertEqual(self.mem.recover(),0)

    def test_bad_paths(self):
        for path in ("..\\x","\\x","//server/x","CON.txt","a.txt:stream","file. ",".../bad","C:demo"):
            with self.subTest(path=path):
                self.assertFalse(self.reg.invoke("list_files",{"path":path})["ok"])

    def test_hard_link(self):
        src=self.root/"fixture.txt"
        src.write_text("private")
        (self.w/"link.txt").hardlink_to(src)
        self.assertFalse(self.reg.invoke("read_text",{"path":"link.txt"})["ok"])

    def test_invalid_and_truncated(self):
        for payload in (packet({"content":"incompleto"}),packet({"content":"erro"},"length")+b"data: [DONE]\n",
                        packet({"role":"system"},"stop")+b"data: [DONE]\n"):
            with self.assertRaises(ValueError):
                parse_stream(io.BytesIO(payload),lambda _:None)

    def test_fragments(self):
        one={"index":0,"id":"foo","function":{"name":"read_text","arguments":'{"path":'}}
        two={"index":0,"function":{"arguments":'"a.txt"}'}}
        data=packet({"tool_calls":[one]})+packet({"tool_calls":[two]},"tool_calls")+b"data: [DONE]\n"
        msg=parse_stream(io.BytesIO(data),lambda _:None)
        self.assertEqual(json.loads(msg["tool_calls"][0]["function"]["arguments"]),{"path":"a.txt"})

    def test_resource_limits(self):
        ok=dict(engines=0,vram=2**30,ram=8*2**30,disk=12*2**30)
        guard(ok)
        for key,value in dict(engines=1,vram=5*2**30,ram=2**30,disk=2**30).items():
            with self.assertRaises(RuntimeError):
                guard({**ok,key:value})

    def test_effect_batch_blocked(self):
        self.approved=True
        msg=call("save_note",text="hello")
        msg["tool_calls"].append(dict(call("local_time")["tool_calls"][0],id="two"))
        self.assertEqual(Agent(Engine(msg),self.reg).run("x")["status"],"invalid")
        self.assertFalse(list(self.w.iterdir()))

    def test_inspect_before_decision(self):
        reg=Registry()
        ui=Controls(Window(0,1,"fixture"),lambda text:False,self.stop)
        ui.register(reg)
        e=Engine({"role":"assistant","content":"ok"})
        agent=Agent(e,reg)
        with patch.object(ui,"_call",return_value={"controls":[],"limited":False}):
            result=agent.run("confira")
        self.assertEqual(result["trace"][0]["tool"],"inspect_window")
        self.assertEqual(e.inputs[0][-1]["role"],"tool")
        self.assertFalse(agent.history)

    def test_app_not_discovered(self):
        apps=Apps(lambda _:True,self.stop)
        with patch.object(apps,"discover",return_value=[]), self.assertRaises(KeyError):
            apps.activate("unknown")

    def test_no_unverified_window(self):
        ui=Controls(Window(0,1,"fixture"),lambda _:True,self.stop)
        reg=Registry()
        ui.register(reg)
        with patch.object(ui,"_call",side_effect=RuntimeError()):
            result=Agent(Engine(),reg).run("confira")
        self.assertEqual(result["status"],"error")

    def test_stale_control_blocked(self):
        ui=Controls(Window(0,1,"fixture"),lambda _:False,self.stop)
        ui.snapshot={"1":{"action":"toggle","state":"Off","type":"CheckBox","name":"ABC"}}
        with self.assertRaises(PermissionError):
            ui.change("1","On")
        with self.assertRaises(KeyError):
            ui.change("1","On")

    def test_image_not_in_history(self):
        e=Engine({"role":"assistant","content":"ok"})
        a=Agent(e,Registry())
        a.run("veja",image="ZmFrZQ==")
        self.assertEqual(a.history,[])
