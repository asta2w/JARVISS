import json
import unittest
from threading import Event
from unittest.mock import Mock
from jarvis.windows import Controls,Window
from jarvis.core import Agent
from jarvis.tools import Registry,StaleTarget
from benchmarks.adaptation import Probe


class Adaptation(unittest.TestCase):
    def setUp(self):
        self.reg=Registry()
        self.ui=Controls(Window(1,2,"Teste"),Mock(return_value=True),Event())
        self.ui.register(self.reg)
        self.row={"id":"1","type":"CheckBox","action":"toggle","state":"Off",
                  "runtime":"runtime1","name":"Painel avançado"}
        self.view={"limited":False,"controls":[self.row]}
        self.ui._call=Mock()

    def test_expired_ids(self):
        self.ui._call.return_value=self.view
        self.ui.inspect()
        self.ui.inspect()
        with self.assertRaises(KeyError): self.ui.change("1","On")
        self.ui.approve.assert_not_called()

    def test_ambiguous_failure_stops(self):
        self.ui._call.side_effect=[self.view,RuntimeError()]
        result=Agent(Probe(),self.reg).run("teste")
        self.assertEqual(result["status"],"unconfirmed")
        self.assertEqual(self.ui._call.call_count,2)

    def test_unstable_budget(self):
        self.ui._call.side_effect=[self.view,StaleTarget()]*3
        result=Agent(Probe(),self.reg).run("teste")
        self.assertEqual(result["status"],"recovery_stopped")
        self.assertEqual(self.ui.approve.call_count,3)

    def test_new_permission(self):
        self.ui.approve.side_effect=[True,False]
        self.ui._call.side_effect=[self.view,StaleTarget(),self.view]
        result=Agent(Probe(),self.reg).run("teste")
        self.assertEqual(result["status"],"denied")
        self.assertEqual(self.ui._call.call_count,3)

    def test_reobserve_and_protect_trace(self):
        after={"limited":False,"controls":[dict(self.row,state="On")]}
        self.ui._call.side_effect=[self.view,StaleTarget(),self.view,{"verified":True},after]
        result=Agent(Probe(),self.reg).run("teste")
        self.assertEqual(result["status"],"answered")
        self.assertEqual(self.ui.approve.call_count,2)
        self.assertNotIn("Painel",json.dumps(result["trace"]))
        self.assertEqual(self.ui._call.call_count,5)

    def test_reverted_state_is_not_success(self):
        self.ui._call.side_effect=[self.view,{"verified":True},self.view]
        result=Agent(Probe(),self.reg).run("teste")
        self.assertEqual(result["status"],"unconfirmed")
        self.ui.approve.assert_called_once()
        self.assertEqual(self.ui.transitions,{})

    def test_no_change_revalidates(self):
        self.ui._call.side_effect=[self.view,StaleTarget()]
        self.ui.inspect()
        with self.assertRaises(StaleTarget): self.ui.change("1","Off")
        self.ui.approve.assert_not_called()
