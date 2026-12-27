import unittest
from jarvis.server import choose_model
from jarvis.session import Session


class Routing(unittest.TestCase):
    snapshot=dict(ram=8*2**30,vram=2*2**30,disk=15*2**30,engines=0)
    models={"4B":True,"2B":True}

    def test_default(self):
        self.assertEqual(Session().server.requested,"auto")
        self.assertEqual(choose_model(self.snapshot,False,self.models),"4B")

    def test_pressure(self):
        for field,size in (("vram",3.25),("ram",5.5)):
            self.assertEqual(choose_model({**self.snapshot,field:size*2**30},False,self.models),"2B")

    def test_no_download(self):
        self.assertEqual(choose_model(self.snapshot,False,{"2B":False}),"2B")
        self.assertEqual(choose_model(self.snapshot,True,{"4B":False,"2B":True}),"2B")
        with self.assertRaises(RuntimeError): choose_model(self.snapshot,True,{"4B":False})
        with self.assertRaises(RuntimeError): choose_model(self.snapshot,False,{})

    def test_guard(self):
        with self.assertRaises(RuntimeError): choose_model(dict(self.snapshot,engines=1),False,self.models)
        with self.assertRaises(RuntimeError): choose_model(dict(self.snapshot,vram=5*2**30),False,self.models)
