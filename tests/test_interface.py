import unittest
from unittest.mock import patch
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QPushButton, QComboBox
from jarvis.chat import Chat
from jarvis.review import review_memories,review_routines
from jarvis.memory import Memory
from jarvis.procedures import record,catalog


class Interface(unittest.TestCase):
    def setUp(self):
        self.chat=Chat(auto=False)
        self.chat.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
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
