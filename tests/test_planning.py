import json
import tempfile
import unittest
from pathlib import Path
from threading import Event

from jarvis.memory import Memory
from jarvis.skills import install
from jarvis.tools import Registry, build_registry


class PlanningTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=Path("state/tmp").absolute())
        self.addCleanup(self.tmp.cleanup)
        self.memory = Memory(Path(self.tmp.name) / "memory.db")
        self.addCleanup(self.memory.close)
        self.approved = False
        self.registry = install(build_registry(Path(self.tmp.name), self.memory), Path(self.tmp.name), self.memory,
                                lambda _: self.approved, Event(), provisional={})

    def test_plan_lifecycle_and_resume(self):
        self.approved = True
        result = self.registry.invoke("start_plan", {
            "goal": "Preparar ambiente de desenvolvimento",
            "steps_json": json.dumps([dict(title=t,tool="list_files",resource=".",criterion="member",expected="memory.db") for t in ("Inventariar", "Validar dependências", "Executar testes")])
        })
        self.assertTrue(result["ok"])
        plan_id = result["evidence"]["id"]
        self.assertEqual(result["evidence"]["status"], "active")
        self.assertEqual(len(result["evidence"]["steps"]), 3)
        with self.assertRaises(ValueError):
            self.memory.update_plan(plan_id, 2, "in_progress", "pular etapas")

        self.assertTrue(self.registry.invoke("list_files",{"path":"."})["ok"])
        progress = self.registry.invoke("update_plan", {
            "plan_id": plan_id, "step_index": "0", "status": "completed",
            "note_text": "Inventário verificado"
        })
        self.assertTrue(progress["ok"])
        self.assertEqual(progress["evidence"]["current_step"], 1)
        self.assertEqual(self.registry.invoke("get_plan", {"plan_id": plan_id})["evidence"]["steps"][0]["status"], "completed")
        self.assertEqual(self.registry.invoke("list_active_plans", {})["evidence"][0]["id"], plan_id)

        for index in (1, 2):
            self.assertTrue(self.registry.invoke('list_files',{'path':'.'})['ok'])
            self.assertTrue(self.registry.invoke("update_plan", {
                "plan_id": plan_id, "step_index": str(index), "status": "completed",
                "note_text": "Validado"
            })["ok"])
        self.assertEqual(self.registry.invoke("get_plan", {"plan_id": plan_id})["evidence"]["status"], "completed")
        self.assertEqual(self.registry.invoke("list_active_plans", {})["evidence"], [])

    def test_plan_creation_requires_approval(self):
        result = self.registry.invoke("start_plan", {
            "goal": "Não persistir sem aprovação",
            "steps_json": '["Etapa"]'
        })
        self.assertFalse(result["ok"])
        self.assertTrue(self.registry.blocked)
        self.assertEqual(self.memory.list_plans(), [])

    def test_plan_limits_and_validation(self):
        with self.assertRaises(ValueError):
            self.memory.create_plan("x", [])
        with self.assertRaises(ValueError):
            self.memory.create_plan("x", [""])
        with self.assertRaises(ValueError):
            self.memory.create_plan("x", ["Etapa"] * 13)
        plan = self.memory.create_plan("Teste", ["Uma etapa"])
        with self.assertRaises(ValueError):
            self.memory.update_plan(plan["id"], 0, "invented")
        with self.assertRaises(ValueError):
            self.memory.update_plan(plan["id"], 4, "completed", "sem etapa")
        with self.assertRaises(ValueError):
            self.memory.update_plan(plan["id"], 0, "completed", "")
        with self.assertRaises(ValueError):
            self.memory.get_plan("missing")

    def test_capability_discovery_is_read_only(self):
        result = self.registry.invoke("discover_capabilities", {"query": "plano tarefa"})
        self.assertTrue(result["ok"])
        names = {item["name"] for item in result["evidence"]}
        self.assertIn("start_plan", names)
        self.assertIn("get_plan", names)
        self.assertIn("start_plan", self.registry.effects)
        self.assertNotIn("discover_capabilities", self.registry.effects)
        self.assertTrue(any(item["name"] == "start_plan" and item["effect"] for item in result["evidence"]))


if __name__ == "__main__":
    unittest.main()
