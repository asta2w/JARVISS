import unittest
from unittest.mock import Mock, patch
from threading import Event
from jarvis.chat import delivery_label
from jarvis.session import Session
from jarvis.perception import Sight


class TestLoop(unittest.TestCase):
    def test_wrong_final_number(self):
        from benchmarks.score_loop import score
        from pathlib import Path
        import json
        folder=Path(__file__).resolve().parents[1]/"evidence"/"benchmarks"/"0126-loop"
        data=json.loads((folder/"loop-1798513430740275500.json").read_text(encoding="utf8"))
        data["rows"][0]["answer"]="63 + 1 = 64"
        self.assertFalse(score(data)["checks"]["math"])

    def test_delivery(self):
        for status,proof,label in [
            ("answered","not_assessed","Resposta gerada"),
            ("answered","unconfirmed","Entrega não comprovada"),
            ("answered","steps_verified","Etapas verificadas"),
            ("denied","steps_verified","Permissão recusada")]:
            self.assertEqual(delivery_label(dict(status=status,delivery=proof)),label)

    def test_caption(self):
        win=Mock(title="Oficina")
        sight=Sight(win,Event())
        with patch.object(sight,"check"),patch("jarvis.perception.ocr",return_value="Oficina\nMinha Oficina"):
            self.assertEqual(sight.read(True),{"ocr":"Minha Oficina"})

    def test_wrapped_caption(self):
        win=Mock(title="Editor • demo")
        sight=Sight(win,Event())
        with patch.object(sight,"check"),patch("jarvis.perception.ocr",return_value="Editor\n• demo\nAjustes"):
            self.assertEqual(sight.read(True),{"ocr":"Ajustes"})

    def test_focus(self):
        engine=Mock()
        engine.request.return_value={"content":"azul"}
        Session.describe_screen(engine,b"x",Event(),"Cor do botão?")
        self.assertIn("Cor do botão?",engine.request.call_args.args[0][1]["content"][0]["text"])

    def test_overlay(self):
        from PySide6.QtWidgets import QApplication
        from jarvis.chat import Chat
        app=QApplication.instance() or QApplication(["tests","-platform","offscreen"])
        ui=Chat(auto=False)
        with patch.object(ui,"listen") as listen:
            ui.overlay.mic.click()
            listen.assert_called_once_with()
        ui.paused=True
        ui.overlay.mic.click()
        self.assertFalse(ui.conversation)
        self.assertIn("retome",ui.status.text())
        ui.handle({"event":"world_state","scope":"scenario","facts":2,"updates":2})
        self.assertIn("Cenario hipotetico",ui.world_label.text())
        ui.handle({"event":"world_state","scope":"workspace","facts":1,"updates":1})
        self.assertIn("Estado compartilhado",ui.world_label.text())
        ui.handle({"event":"catalog","names":["read_text"]})
        self.assertIn("sem teste",ui.health.toolTip())
        ui.handle({"event":"tool_end","tool":"read_text","ok":True,"ms":1})
        self.assertIn("read_text · ok",ui.health.toolTip())
        ui.handle({"event":"catalog","names":[]})
        self.assertNotIn("read_text",ui.health.toolTip())
        ui.overlay.refresh_timer.stop()
        ui.timer.stop()
        ui.clock.stop()
        ui.session.close()
        ui.overlay.deleteLater()
        ui.deleteLater()
