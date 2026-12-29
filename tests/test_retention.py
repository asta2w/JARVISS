import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import patch, Mock

from jarvis.session import Session, storage
from jarvis.world_state import WorldState


class Retention(unittest.TestCase):
    def setUp(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        self.world = WorldState(db)
        self.world.ingest("Projeto Sol usa Norte. Apenas teoria.")

    def test_exit_requires_explicit_control(self):
        for text in ("N\u00e3o pode executar.", "Pode executar?", "Na pratica, o que muda?",
                     "Se eu disser 'agora execute', o que acontece?", "Nao vamos executar.",
                     "Sair da teoria apenas se eu confirmar.", "Saia da teoria. Agora execute se autorizado."):
            self.assertEqual(self.world.ingest(text)["scope"], "scenario", text)
        self.assertEqual(self.world.ingest("Sair da teoria.")["scope"], "workspace")

    def test_no_question_negation_or_partial_swap(self):
        self.world.ingest("Projeto Sol Azul usa Sul.")
        before = self.world.facts()
        for text in ("Projeto Sol usa Leste?", "Nao troque Projeto Sol e Projeto Sol Azul.",
                     "Troque Projeto Sol Azul.", "Troque Projeto Sol e Projeto Sol Azul?"):
            self.world.ingest(text)
            self.assertEqual(self.world.facts(), before)

    def test_kinds_are_separate(self):
        for kind in ("Objetivo","Restri\u00e7\u00e3o","Hip\u00f3tese","Decis\u00e3o"):
            self.world.ingest(kind+" [rota]: Projeto Lua usa Leste.")
        self.assertEqual(len(self.world.directives()),4)
        self.assertEqual(len(self.world.facts()),1)
        self.assertEqual(self.world.scope,"scenario")

    def test_revoke_and_replay(self):
        text = "Restricao [cor]: violeta"
        self.world.ingest(text,"turn1")
        self.world.ingest("Restricao [cor]: azul")
        self.assertNotIn("violeta",self.world.context())
        self.world.ingest("Revogar restricao [cor]")
        self.world.ingest(text,"turn1")
        self.assertEqual(self.world.directives(),[])
        self.assertNotIn("azul",self.world.context())
        self.assertEqual(self.world.revision(),3)

    def test_scope_and_cache(self):
        session = Session()
        session.server = Mock()
        session._sync_world(self.world,None)
        for text in ("Restricao [cor]: verde","Projeto Lua usa Sul. Apenas teoria.",
                     "Retome o Projeto Sol.","Revogar restricao [cor]"):
            session.history.append("old")
            session.navigation["target"] = "old"
            session.provisional["tone"] = "old"
            self.world.ingest(text)
            session._sync_world(self.world,None)
            self.assertFalse(session.history or session.navigation or session.provisional)
        self.assertEqual(session.server.close.call_count,4)

    def test_ambiguous_resume_never_calls_engine(self):
        with TemporaryDirectory() as folder, patch("jarvis.session.STATE",Path(folder)):
            with storage() as mem:
                world=WorldState(mem.db)
                world.ingest("Projeto Sol usa Norte. Apenas teoria.")
                world.ingest("Projeto Sol Azul usa Sul. Apenas teoria.")
            session=Session()
            with patch.object(session.server,"start") as start:
                result=session.run("Retome o cenario Sol.",lambda e:None,Event())
                self.assertIn("nome completo",result["answer"])
                start.assert_not_called()

    def test_restart_and_other_connection(self):
        with TemporaryDirectory() as folder:
            path=Path(folder)/"world.db"
            db=sqlite3.connect(path)
            world=WorldState(db)
            world.ingest("Restricao [cor]: violeta")
            for n in range(1,101):
                world.ingest(f"Quanto vale {n}?")
                if n in (10,30,100):
                    self.assertIn("violeta",world.context())
            db.close()
            db=sqlite3.connect(path)
            other=sqlite3.connect(path)
            try:
                world=WorldState(db)
                self.assertIn("violeta",world.context())
                WorldState(other).ingest("Revogar restricao [cor]")
                self.assertNotIn("violeta",world.context())
            finally:
                db.close()
                other.close()
