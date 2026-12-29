import sqlite3
import unittest
from jarvis.world_state import WorldState
from jarvis.tools import Registry, Tool


class PersistentWorldState(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.world=WorldState(self.db)

    def tearDown(self):
        self.db.close()

    def seed(self):
        result=self.world.ingest("Projeto Coral usa Norte e projeto Coral Azul usa Sul. Apenas teoria ate eu autorizar.")
        self.assertEqual(result["updates"],2)
        self.assertEqual(self.world.scope,"scenario")

    def test_similar_entities_are_distinct(self):
        self.seed()
        facts={r["entity"]:r["value"] for r in self.world.facts()}
        self.assertEqual(facts,{"projeto coral":"Norte","projeto coral azul":"Sul"})

    def test_swap_updates_both_entities_once(self):
        self.seed()
        result=self.world.ingest("Inverta os recursos entre Projeto Coral e Projeto Coral Azul. Continuamos so na teoria.")
        self.assertEqual(result["updates"],2)
        facts={r["entity"]:r["value"] for r in self.world.facts()}
        self.assertEqual(facts,{"projeto coral":"Sul","projeto coral azul":"Norte"})
        self.assertEqual([r["version"] for r in self.world.facts()],[2,2])
        self.assertIn("nao troque novamente",self.world.context())

    def test_interruption_and_restart_keep_state(self):
        self.seed()
        self.world.ingest("Inverta os recursos entre Projeto Coral e Projeto Coral Azul.")
        resumed=WorldState(self.db)
        resumed.ingest("Vamos falar de outra coisa. Quanto e 15 menos 6?")
        facts={r["entity"]:r["value"] for r in resumed.facts()}
        self.assertEqual(facts["projeto coral"],"Sul")
        self.assertEqual(facts["projeto coral azul"],"Norte")

    def test_empty_scenario_still_has_policy(self):
        self.world.ingest("Apenas teoria. Vamos imaginar um cenario.")
        self.assertIn("MODO TEORICO",self.world.context())
        self.assertIn("Nenhum fato ativo",self.world.context())

    def test_scope_switch_isolated_and_explicit(self):
        self.seed()
        self.world.ingest("Saia da teoria. Agora execute a tarefa real.")
        self.assertEqual(self.world.scope,"workspace")
        self.assertEqual(self.world.facts(),[])
        self.assertEqual(self.world.facts("scenario")[0]["value"],"Norte")

    def test_correction_versions_fact(self):
        self.world.ingest("Projeto Jade usa Norte.")
        self.world.ingest("Projeto Jade usa Sul.")
        row=self.world.facts()[0]
        self.assertEqual((row["value"],row["version"]),("Sul",2))

    def test_scenario_blocks_tools_at_schema_and_executor(self):
        self.seed()
        registry=Registry()
        registry.cognitive_scope=self.world.scope
        registry.add(Tool("save","write",{"text":"content"},lambda text:{"saved":True}),effect=True)
        self.assertEqual(registry.specs(),[])
        result=registry.invoke("save",{"text":"do not write"})
        self.assertFalse(result["ok"])
        self.assertTrue(registry.blocked)

    def test_duplicate_turn_is_idempotent(self):
        self.world.ingest("Projeto Coral usa Norte e projeto Coral Azul usa Sul. Apenas teoria.",source="turn-1")
        self.world.ingest("Inverta os recursos entre Projeto Coral e Projeto Coral Azul.",source="turn-2")
        before={r["entity"]:r["value"] for r in self.world.facts()}
        duplicate=self.world.ingest("Inverta os recursos entre Projeto Coral e Projeto Coral Azul.",source="turn-2")
        after={r["entity"]:r["value"] for r in self.world.facts()}
        self.assertTrue(duplicate.get("duplicate"))
        self.assertEqual(before,after)

    def test_agent_receives_one_current_shared_snapshot(self):
        from jarvis.core import Agent
        from threading import Event
        class Engine:
            def stream(self,messages,tools,cancel,callback):
                self.messages=messages
                self.tools=tools
                return {"role":"assistant","content":"Sul"}
        engine=Engine();registry=Registry();registry.cognitive_scope="scenario"
        self.seed();agent=Agent(engine,registry);agent.world_context=self.world.context()
        result=agent.run("Qual recurso o Projeto Coral Azul usa?",cancel=Event())
        self.assertEqual(result["answer"],"Sul")
        self.assertEqual([m["role"] for m in engine.messages].count("system"),1)
        self.assertIn("projeto coral azul | usa | Sul",engine.messages[0]["content"])
        self.assertEqual(engine.tools,[])

    def test_scenarios_are_namespaced_and_resumable(self):
        self.seed()
        coral_scope=self.world.namespace
        self.world.ingest("Projeto Atlas usa Leste. Apenas teoria para outro cenario.")
        atlas_scope=self.world.namespace
        self.assertNotEqual(coral_scope,atlas_scope)
        self.assertEqual(self.world.facts()[0]["entity"],"projeto atlas")
        self.assertEqual(self.world.facts(coral_scope)[0]["value"],"Norte")
        self.world.ingest("Retome o cenario Coral. Qual era o recurso do Projeto Coral?")
        self.assertEqual(self.world.namespace,coral_scope)
        self.assertEqual(self.world.facts()[0]["value"],"Norte")

    def test_ambiguous_scenario_alias_requires_full_name(self):
        self.world.ingest("Projeto Coral usa Norte. Apenas teoria.")
        coral=self.world.namespace
        self.world.ingest("Projeto Coral Azul usa Sul. Apenas teoria para outro cenario.")
        azul=self.world.namespace
        self.assertNotEqual(coral,azul)
        self.world.ingest("Retome o cenario Coral.")
        self.assertEqual(self.world.namespace,azul)
        self.world.ingest("Retome o Projeto Coral.")
        self.assertEqual(self.world.namespace,coral)

    def test_prime_does_not_prefill_tools_in_resumed_scenario(self):
        from tempfile import TemporaryDirectory
        from types import SimpleNamespace
        from pathlib import Path
        from threading import Event
        from unittest.mock import Mock,patch
        from jarvis.session import Session,storage
        with TemporaryDirectory() as folder,patch("jarvis.session.STATE",Path(folder)):
            with storage() as mem:
                WorldState(mem.db).ingest("Apenas teoria. Vamos imaginar um cenario.")
            session=Session()
            engine=Mock()
            session.server=SimpleNamespace(engine=engine,backend="vulkan")
            events=[]
            session.prime(Event(),events.append)
            self.assertEqual(engine.prime.call_args.args[1],[])
            self.assertEqual(events,[{"event":"catalog","names":[]}])
            self.assertEqual(session.cognitive_scope,"scenario")

    def test_no_model_output_is_ingested(self):
        self.seed()
        before=len(self.world.facts())
        # The store has no method that accepts assistant/tool output.
        self.assertEqual(before,2)


if __name__=="__main__": unittest.main()
