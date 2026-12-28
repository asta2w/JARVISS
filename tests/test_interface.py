import unittest
from unittest.mock import patch, Mock
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QPushButton, QComboBox
from jarvis.chat import Chat
from jarvis.desktop import Desktop
from jarvis.review import review_memories,review_routines
from jarvis.memory import Memory
from jarvis.procedures import record,catalog


class Interface(unittest.TestCase):
    def setUp(self):
        self.chat=Chat(auto=False)
        self.chat.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        self.chat.overlay.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        self.chat.show()
        self.chat.app.processEvents()
        self.addCleanup(self.chat.close)
        self.mem=Memory(":memory:")
        self.addCleanup(self.mem.close)

    def test_panel(self):
        ui=self.chat
        self.assertFalse(ui.findChildren(QComboBox))
        self.assertTrue(ui.rail.isHidden())
        for width,height in [(845,590),(1050,735)]:
            ui.resize(width,height)
            ui.stats_btn.click()
            ui.app.processEvents()
            self.assertTrue(ui.rail.isVisible())
            self.assertGreater(ui.entry.width(),400)
            self.assertTrue(ui.panel.geometry().right()<ui.rail.geometry().left())
            ui.stats_btn.click()
        ui.suggest("Olá")
        self.assertEqual(ui.entry.text(),"Olá")
        ui.user_line(" teste ")
        ui.bot_line()
        ui.append("resposta")
        self.assertIn("resposta",ui.output.toPlainText())
        ui.clear()
        self.assertEqual(ui.pages.currentIndex(),0)

    def test_compact_overlay_uses_same_chat_session(self):
        ui=self.chat
        ui.toggle_compact()
        self.assertTrue(ui.compact)
        self.assertTrue(ui.overlay.isVisible())
        self.assertTrue(ui.isHidden())
        ui.overlay.entry.setText("Abra o YouTube")
        with patch.object(ui,"submit") as submit:
            ui.overlay.send()
            submit.assert_called_once_with()
        self.assertEqual(ui.entry.text(),"Abra o YouTube")
        self.assertEqual(ui.overlay.entry.text(),"")
        ui.show_full()
        self.assertFalse(ui.compact)
        self.assertFalse(ui.overlay.isVisible())
        self.assertTrue(ui.isVisible())

    def test_chat_perception_is_on_demand_and_revocable(self):
        ui=self.chat
        self.assertFalse(ui.session.perception)
        self.assertIsNone(ui.sight_target())
        target=Mock(title="Editor")
        def shared():
            ui.share=(target,None,False)
        with patch.object(Desktop,"sharing",side_effect=shared):
            ui.sharing()
        self.assertIs(ui.preview_target,target)
        ui.share=None  # one-shot attachment consumed
        with patch.object(ui,"ask",return_value=True),patch.object(ui,"capture_live"):
            ui.toggle_sight()
        self.assertTrue(ui.session.perception)
        self.assertIs(ui.sight_target(),target)
        ui.pending.append(("continue",None,target))
        ui.toggle_sight()
        self.assertFalse(ui.session.perception)
        self.assertIsNone(ui.pending[0][2])
        self.assertIsNone(ui.sight_target())
        self.assertTrue(ui.cancel.is_set())

    def test_live_preview_is_explicit_and_stoppable(self):
        ui=self.chat
        ui.preview_target=Mock(title="Notepad")
        with patch.object(ui,"ask",return_value=True):
            ui.toggle_live_preview()
        self.assertTrue(ui.preview_active)
        self.assertTrue(ui.live_timer.isActive())
        self.assertTrue(ui.preview_box.isVisible())
        self.assertEqual(ui.live_btn.text(),"Desativar prévia")
        generation=ui.preview_generation
        ui.stop_live_preview()
        self.assertFalse(ui.preview_active)
        self.assertFalse(ui.live_timer.isActive())
        self.assertTrue(ui.preview_box.isHidden())
        ui.handle({"event":"live_error","generation":generation,"text":"janela fechada"})
        self.assertFalse(ui.preview_active)

    def test_overlay_exposes_active_vision_and_revocation(self):
        ui=self.chat
        ui.preview_target=Mock(title="Test window")
        with patch.object(ui,"ask",return_value=True),patch.object(ui,"capture_live"):
            ui.toggle_live_preview()
        ui.toggle_compact()
        ui.overlay.refresh()
        self.assertTrue(ui.overlay.vision.isVisible())
        self.assertIn("Test window",ui.overlay.vision.toolTip())
        ui.overlay.vision.click()
        self.assertFalse(ui.preview_active)
        self.assertTrue(ui.overlay.vision.isHidden())

    def test_continuous_voice_can_be_stopped_without_canceling_task(self):
        ui=self.chat
        with patch.object(Desktop,"listen",side_effect=lambda:setattr(ui,"listening",True)):
            ui.listen()
            self.assertTrue(ui.conversation)
            ui.busy=True
            ui.listen()
        self.assertFalse(ui.conversation)
        self.assertTrue(ui.micstop.is_set())
        self.assertTrue(ui.busy)
        self.assertFalse(ui.cancel.is_set())

    def test_continuous_voice_rearms_after_speech_output(self):
        ui=self.chat
        ui.conversation=True
        ui.voice.proc=Mock(returncode=0)
        ui.voice.proc.poll.return_value=0
        with patch.object(Desktop,"listen",side_effect=lambda:setattr(ui,"listening",True)) as listen:
            ui.tick()
        listen.assert_called_once_with()
        self.assertTrue(ui.listening)
        self.assertTrue(ui.conversation)

    def click(self,method,title):
        def run(dialog):
            buttons=[b for b in dialog.findChildren(QPushButton) if b.text()==title]
            self.assertEqual(len(buttons),1)
            buttons[0].click()
        with patch.object(QDialog,"exec",run),patch.object(self.chat,"ask",return_value=True):
            method(self.chat,self.mem)

    def test_loading_failure_keeps_queue_paused(self):
        self.chat.pending.append(("rascunho",None))
        self.chat.handle({"event":"warm","ok":False,"text":"Sem recursos"})
        self.assertTrue(self.chat.paused)
        self.assertEqual(self.chat.pending[0][0],"rascunho")
        self.assertFalse(self.chat.busy)

    def test_review_dialog(self):
        for name in ("laranja","azul"): self.mem.remember("personal","cor = "+name)
        self.click(review_memories,"Unir e salvar")
        self.assertEqual(len(self.mem.search("cor")),1)
        self.click(review_memories,"Desfazer união")
        self.assertEqual(len(self.mem.search("cor")),2)

    def test_procedure_dialog(self):
        steps=["local_time","system_info"]
        result={"status":"answered","trace":[dict(event="tool_end",tool=t,ok=True) for t in steps]}
        for task in ("a","b"): record(self.mem,task,result,steps)
        self.click(review_routines,"Revisar e ativar")
        self.assertEqual(next(catalog(self.mem))["status"],"active")
        self.click(review_routines,"Desativar")
        self.assertEqual(next(catalog(self.mem))["status"],"disabled")
