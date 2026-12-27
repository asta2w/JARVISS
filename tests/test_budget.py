import unittest
from unittest.mock import Mock, patch
from contextlib import nullcontext
from jarvis.budget import route,Pressure,GIB
from jarvis.session import Session
from jarvis.memory import Memory
from jarvis.tools import Registry
from jarvis.skills import install
from threading import Event


class Budget(unittest.TestCase):
    models={"4B":True,"2B":True}
    busy=dict(cpu=32,ram=5.5*GIB,vram=6*GIB,engines=0,disk=15*GIB)

    def test_cpu_no_projector(self):
        r=route(self.busy,self.models)
        self.assertEqual((r.model,r.backend,r.threads,r.vision),("2B","cpu",2,False))
        with self.assertRaises(RuntimeError): route(self.busy,self.models,True)

    def test_busy_cpu_or_low_memory(self):
        for key,v in dict(cpu=83,ram=5*GIB,disk=8*GIB,engines=1).items():
            with self.assertRaises(RuntimeError): route(dict(self.busy,**{key:v}),self.models)
        with self.assertRaises(RuntimeError): route(self.busy,{"4B":True})

    def test_busy_3d(self):
        s=dict(self.busy,ram=9*GIB,vram=GIB,gpu_busy=True)
        self.assertEqual(route(s,self.models).backend,"cpu")
        s["gpu_busy"]=False
        self.assertEqual(route(s,self.models).backend,"vulkan")
        self.assertTrue(route(s,self.models).vision)

    def test_defer_projector(self):
        s=dict(self.busy,ram=6.5*GIB,vram=2.7*GIB)
        self.assertFalse(route(s,self.models).vision)
        self.assertTrue(route(s,self.models,True).vision)

    def test_pressure(self):
        p=Pressure("vulkan")
        self.assertEqual(p.check(5*GIB,7.3*GIB),"ok")
        self.assertEqual(p.check(5*GIB,4*GIB),"ok")
        self.assertEqual(p.check(5*GIB,7.3*GIB),"ok")
        self.assertEqual(p.check(5*GIB,7.3*GIB),"release")
        self.assertEqual(p.check(5*GIB,7.8*GIB),"critical")
        cpu=Pressure("cpu")
        self.assertEqual(cpu.check(4*GIB,7.9*GIB),"ok")
        self.assertEqual(cpu.check(GIB,2*GIB),"critical")

    def test_complex_route(self):
        s=dict(self.busy,ram=5.9*GIB,vram=1.5*GIB)
        self.assertEqual(route(s,self.models).model,"2B")
        self.assertEqual(route(s,self.models,complex_task=True).model,"4B")

    def test_context(self):
        s=dict(self.busy,vram=3.2*GIB)
        self.assertEqual(route(s,self.models).ctx,6144)
        self.assertEqual(route(s,self.models,complex_task=True).ctx,8192)

    def test_vision_request_keeps_warm_cpu(self):
        s=Session(auto_vision=True)
        s.server.backend="cpu"
        s.server.proc=Mock()
        s.server.proc.poll.return_value=None
        m=Memory(":memory:")
        self.addCleanup(m.close)
        with patch("jarvis.session.storage",return_value=nullcontext(m)),patch("jarvis.budget.dedicated_bytes",return_value=6*GIB):
            out=s.run("imagem",lambda _:None,Event(),png=b"test")
        self.assertEqual(out["status"],"vision_deferred")
        s.server.proc.terminate.assert_not_called()

    def test_discovery(self):
        s=Session()
        s.server.backend="cpu"
        m=Memory(":memory:")
        self.addCleanup(m.close)
        reg=install(Registry(),None,m,lambda _:False,Event())
        s.optimize(reg)
        names=lambda:{x["function"]["name"] for x in reg.specs()}
        self.assertIn("discover_capabilities",names())
        self.assertNotIn("remember",names())
        self.assertTrue(reg.invoke("discover_capabilities",{"query":"remember"})["ok"])
        self.assertIn("remember",names())
        self.assertFalse(reg.invoke("remember",{"text":"registro"})["ok"])
        self.assertFalse(m.export())
