from unittest.mock import patch,Mock
import unittest
from threading import Event
from PySide6.QtCore import Qt
from jarvis.companion import Companion
from jarvis.perception import attach_sight,Sight
from jarvis.listen import Silence
from jarvis.tools import Registry
from jarvis.core import Agent
from jarvis.windows import Window


class Perception(unittest.TestCase):
    def test_gate(self):
        gate=Silence()
        quiet=bytes(3200)
        speech=b"\x22\x08"*1600
        self.assertFalse(any(gate.feed(quiet) for i in range(12)))
        self.assertFalse(any(gate.feed(speech) for i in range(4)))
        self.assertFalse(any(gate.feed(quiet) for i in range(7)))
        self.assertTrue(gate.feed(quiet))

    def test_scope(self):
        win=Window(11,22,"teste")
        sight=Sight(win,Event(),focus=lambda:(11,77))
        with patch.object(Window,"check"),patch.object(sight.ui,"inspect") as read:
            with self.assertRaises(PermissionError): sight.read()
            read.assert_not_called()

    def test_explicit_window_scope_allows_read_only_when_other_window_focused(self):
        win=Window(11,22,"Editor")
        sight=Sight(win,Event(),focus=lambda:(99,77),fixed_scope=True)
        with patch.object(Window,"check"),patch("jarvis.perception.USER") as user:
            user.IsIconic.return_value=False
            user.IsWindowVisible.return_value=True
            sight.check()
            user.IsIconic.return_value=True
            with self.assertRaises(PermissionError): sight.check()

    def test_stop(self):
        stop=Event()
        stop.set()
        sight=Sight(None,stop)
        with self.assertRaises(InterruptedError): sight.changes()

    def test_change(self):
        s=Sight(None,Mock())
        s.cancel.wait.return_value=False
        s.read=Mock(side_effect=["a","a","b"])
        self.assertEqual(s.changes()["agora"],"b")

    def test_no_passive_capture(self):
        reg=Registry()
        reg.compact=True
        attach_sight(reg,None,Event())
        engine=Mock(spec=["complete"])
        engine.complete.return_value={"role":"assistant","content":"Olá"}
        with patch.object(Sight,"read") as read:
            Agent(engine,reg).run("Olá")
            read.assert_not_called()
        self.assertEqual(len(reg.specs()),1)

    def test_screen_mode_enum_matches_executor(self):
        reg=Registry()
        attach_sight(reg,Window(11,22,"Editor"),Event())
        prop=reg.specs()[0]["function"]["parameters"]["properties"]["mode"]
        self.assertEqual(prop["enum"],["controles","agora","ocr","mudancas","visual"])
        state={"controles":[["CheckBox","Grade","checked"]],"parcial":False}
        with patch.object(Sight,"read",return_value=state) as read:
            self.assertTrue(reg.invoke("observe_screen",{"mode":"controles"})["ok"])
            self.assertTrue(reg.invoke("observe_screen",{"mode":"agora"})["ok"])
            self.assertFalse(reg.invoke("observe_screen",{"mode":"arbitrary"})["ok"])
            self.assertEqual(read.call_count,2)

    def test_visual_observation_uses_local_callback(self):
        reg=Registry()
        win=Window(11,22,"Editor")
        vision=Mock(return_value="Editor com um documento aberto")
        attach_sight(reg,win,Event(),vision=vision)
        with patch.object(Sight,"check"),patch.object(Window,"png",return_value=b"png"):
            result=reg.invoke("observe_screen",{"mode":"visual"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["evidence"]["descricao_visual"],"Editor com um documento aberto")
        vision.assert_called_once_with(b"png")
        self.assertTrue(reg.private)

    def test_visual_observation_refuses_without_local_vlm(self):
        reg=Registry()
        attach_sight(reg,Window(11,22,"Editor"),Event())
        with patch.object(Sight,"check"),patch.object(Window,"png",return_value=b"png"):
            result=reg.invoke("observe_screen",{"mode":"visual"})
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"],"Resultado não confirmado. Não repita.")

    def test_ocr_and_compact_control_observation_are_transportable(self):
        from jarvis.core import observation_json
        import json
        evidence={"janela":"Editor","controles":[["Button","Abrir","enabled"]],"parcial":False}
        packet=json.loads(observation_json({"ok":True,"evidence":evidence}))
        self.assertEqual(packet["evidence"],evidence)

    def test_visual_observation_checks_after_inference(self):
        reg=Registry()
        win=Window(11,22,"Editor")
        vision=Mock(return_value="outdated")
        attach_sight(reg,win,Event(),vision=vision)
        with patch.object(Sight,"check",side_effect=[None,None,PermissionError()]),patch.object(Window,"png",return_value=b"png"):
            result=reg.invoke("observe_screen",{"mode":"visual"})
        self.assertFalse(result["ok"])
        self.assertNotIn("outdated",str(result))

    def test_no_window_content_in_history(self):
        reg=Registry()
        attach_sight(reg,None,Event())
        engine=Mock(spec=["complete"])
        engine.complete.side_effect=[dict(role="assistant",content="",tool_calls=[
            dict(type="function",id="t",function=dict(name="observe_screen",arguments='{"mode":"ocr"}'))]),
            dict(role="assistant",content="teste privado")]
        agent=Agent(engine,reg)
        with patch.object(Sight,"read",return_value={"ocr":"teste privado"}):
            result=agent.run("Veja")
        self.assertEqual(result["status"],"answered")
        self.assertNotIn("privado",str(result["trace"]))
        self.assertFalse(agent.history)


class Bar(unittest.TestCase):
    def setUp(self):
        d=self.bar=Companion(auto=False)
        d.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        d.show()
        d.app.processEvents()
        self.addCleanup(d.close)

    def test_compact_submit_and_manual_transcript(self):
        d=self.bar
        d.session.perception=False
        with patch.object(d,"next_task"):
            d.entry.setText("Pergunta 1")
            d.submit()
            self.assertEqual(d.pending[0][0],"Pergunta 1")
            d.user_line("Pergunta 1")
            d.handle(dict(event="tool_start",tool="observe_screen"))
            self.assertTrue(d.panel.isHidden())
            self.assertTrue(d.caption.isVisible())
            self.assertLessEqual(d.height(),100)
            d.expand(True)
            self.assertTrue(d.panel.isVisible())
            self.assertTrue(d.caption.isHidden())
            d.expand(False)
            self.assertEqual(d.height(),60)
            d.pending.clear()

    def test_compact_text_and_clear(self):
        d=self.bar
        d.preview("<b>texto</b> "*70)
        self.assertEqual(d.caption.textFormat(),Qt.TextFormat.PlainText)
        self.assertLess(len(d.caption.text()),200)
        d.clear()
        self.assertTrue(d.caption.isHidden())
        self.assertEqual(d.caption.text(),"")

    def test_default(self):
        self.assertFalse(self.bar.listening)
        self.assertTrue(self.bar.panel.isHidden())
        self.assertTrue(self.bar.session.perception)
        self.bar.toggle_sight()
        self.assertFalse(self.bar.session.perception)

    def test_turn(self):
        d=self.bar
        d.conversation=d.listening=True
        with patch.object(d,"submit") as send:
            d.handle({"event":"transcript","text":"Olá"})
            send.assert_called_once()
        self.assertEqual(d.entry.text(),"Olá")
        d.stop()
        self.assertFalse(d.conversation)

    def test_continue_after_voice(self):
        d=self.bar
        d.conversation=True
        d.voice.proc=Mock(returncode=0)
        d.voice.proc.poll.return_value=0
        with patch("jarvis.desktop.Desktop.listen") as listen:
            d.tick()
            listen.assert_called_once()
            d.stop()
            d.tick()
            listen.assert_called_once()

    def test_partial_does_not_submit(self):
        d=self.bar
        d.conversation=d.listening=True
        with patch.object(d,"submit") as send:
            d.handle({"event":"partial","text":"parcial"})
            self.assertIn("parcial",d.status.text())
            send.assert_not_called()
            d.stop()
            d.handle({"event":"transcript","text":"resultado tardio"})
            send.assert_not_called()
            self.assertFalse(d.entry.text())

    def test_queued_target_revoked(self):
        d=self.bar
        d.pending.append(("pergunta",None,Window(33,44,"Alvo")))
        d.toggle_sight()
        self.assertEqual(d.pending.popleft(),("pergunta",None,None))

    def test_silence(self):
        self.bar.listening=self.bar.conversation=True
        self.bar.handle({"event":"transcript","text":""})
        self.assertFalse(self.bar.conversation)
