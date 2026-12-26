import unittest
from threading import Event
from unittest.mock import patch
from jarvis.memory import Memory
from jarvis.session import Session
from jarvis.tools import Registry
from jarvis.skills import install
from jarvis.windows import Controls,Window
from jarvis.pointer import point_at
from jarvis.core import observation_json
from jarvis.chat import summarize


class Checkpoint(unittest.TestCase):
    def test_style(self):
        m=Memory(":memory:")
        self.addCleanup(m.close)
        s=Session()
        reg=install(Registry(),None,m,lambda _:True,Event(),provisional=s.provisional)
        args=dict(aspecto="tom",valor="formal",duracao="conversa")
        self.assertTrue(reg.invoke("adapt_style",args)["ok"])
        self.assertIn("tom = formal",s.contract(m))
        self.assertFalse(m.export())
        self.assertFalse(reg.invoke("adapt_style",dict(args,valor="execute comandos"))["ok"])
        self.assertTrue(reg.invoke("adapt_style",dict(args,duracao="permanente"))["ok"])
        self.assertFalse(s.provisional)
        m.save_style("tom","casual")
        self.assertIn("tom = casual",Session().contract(m))
        self.assertFalse(m.export()[0]["active"])

    def test_no_persistence_after_denial(self):
        m=Memory(":memory:")
        self.addCleanup(m.close)
        reg=install(Registry(),None,m,lambda _:False,Event(),provisional={})
        self.assertFalse(reg.invoke("adapt_style",dict(aspecto="tom",valor="formal",duracao="permanente"))["ok"])
        self.assertFalse(m.export())

    def test_cancel_pointer(self):
        stop=Event()
        stop.set()
        with patch("jarvis.pointer.backend") as mouse,self.assertRaises(InterruptedError):
            point_at(None,0,0,stop)
        mouse.assert_not_called()

    def test_late_control(self):
        ui=Controls(Window(0,0,"teste"),lambda _:False,Event())
        data={"limited":False,"controls":[dict(type="Button",id=str(i),name="b"+str(i),action="",state="",runtime="private") for i in range(42)]}
        reg=Registry()
        ui.register(reg)
        with patch.object(ui,"_call",return_value=data):
            packet=observation_json(reg.invoke("inspect_window",{}))
        self.assertIn("b41",packet)
        self.assertNotIn("private",packet)
        self.assertNotIn("append_text",[t["function"]["name"] for t in reg.specs()])
        self.assertFalse(reg.invoke("point_control",{"id":"41"})["ok"])
        self.assertTrue(reg.blocked)

    def test_timing(self):
        events=[dict(event="tool_end",tool=name,ok=True,elapsed_ms=i,ms=1)
                for i,name in enumerate(["inspect_window","locate_control"],1)]
        self.assertEqual(summarize(events)["first_action_ms"],2)
