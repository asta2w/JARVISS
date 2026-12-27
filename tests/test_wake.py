import time
import unittest
from unittest.mock import patch
from PySide6.QtCore import Qt
from jarvis.companion import Companion
from jarvis.wake import addressed
from jarvis.listen import SpeechGate


class Activation(unittest.TestCase):
    def test_vocative(self):
        for s in ("árvores", "o assistente chegou", "", "assistentes agora"):
            self.assertIsNone(addressed(s))
        self.assertEqual(addressed("Assistente, leia isso"),"leia isso")
        self.assertEqual(addressed("JÁRVIS!"),"")
        self.assertEqual(addressed("jarvis teste"),"teste")

    def test_gate(self):
        gate=SpeechGate()
        chunks=[]
        silent=bytes(3200)
        sound=(2000).to_bytes(2,"little")*1600
        for _ in range(500):
            self.assertFalse(gate.push(silent,chunks.append))
        self.assertEqual(chunks,[])
        for _ in range(3): gate.push(sound,chunks.append)
        self.assertEqual(chunks,[silent,sound,sound,sound])
        for _ in range(5): self.assertFalse(gate.push(silent,chunks.append))
        self.assertTrue(gate.push(silent,chunks.append))


class HandsFree(unittest.TestCase):
    def setUp(self):
        mock=patch("jarvis.companion.Standby")
        self.worker=mock.start()
        self.addCleanup(mock.stop)
        d=self.bar=Companion(auto=False)
        self.addCleanup(d.close)
        d.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        d.show()
        d.tick()
        self.worker.assert_not_called()
        d.handsfree=d.wake_ready=True
        d.arm()
        self.source=d.standby
        self.source.thread.start.assert_called_once()

    def wake(self):
        self.bar.handle(dict(event="wake",source=self.source,request="teste"))

    def test_typing_wins(self):
        d=self.bar
        d.entry.setText("meu texto")
        self.source.stop.set.assert_called_once()
        with patch.object(d,"submit") as send:
            self.wake()
            send.assert_not_called()
        self.assertEqual(d.entry.text(),"meu texto")

    def test_mute(self):
        d=self.bar
        d.mic.click()
        d.tick()
        self.wake()
        self.assertFalse(d.handsfree or d.standby or d.entry.text())
        self.worker.assert_called_once()

    def test_request_once(self):
        with patch.object(self.bar,"submit") as send:
            self.wake()
            self.wake()
            send.assert_called_once()
            self.assertEqual(self.bar.entry.text(),"teste")

    def test_log(self):
        d=self.bar
        d.started=time.monotonic()
        d.task_load=70
        d.had_delta=False
        with patch("jarvis.companion.diagnostic") as log:
            d.handle(dict(event="result",status="answered",answer="privado",
                          trace=[dict(event="first_delta",elapsed_ms=50,text="privado")]))
            stats=log.call_args.args[0]
            self.assertEqual(stats["first_text_ms"],120)
            self.assertNotIn("privado",str(stats))



class Internals(unittest.TestCase):
    def test_summary(self):
        from benchmarks.diagnostics import summarize_turns
        rows=[dict(type="turn",status="answered",total_ms=i,text="privado") for i in range(1,21)]
        rows.append(dict(type="turn",status="failed",total_ms=999))
        report=summarize_turns(rows)[0]
        self.assertEqual(report["total_ms"],dict(n=20,p50=10,p95=19))
        self.assertEqual(report["attempts"],21)
        self.assertNotIn("privado",str(report))

    def test_recycle_winmm(self):
        import ctypes
        from threading import Event
        from jarvis.listen import record
        chunks=[]
        queued=[]
        def submit(handle,ref,size):
            header=ref._obj
            value=8 if 45<=len(queued)<49 else 0
            ctypes.memset(header.data,value,header.length)
            queued.append(header.data)
            header.recorded=header.length
            header.flags=1
            return 0
        with patch("jarvis.listen.c.WinDLL") as win:
            wave=win.return_value
            wave.waveInOpen.return_value=wave.waveInPrepareHeader.return_value=wave.waveInStart.return_value=0
            wave.waveInAddBuffer.side_effect=submit
            record(Event(),feed=chunks.append,standby=True)
            wave.waveInClose.assert_called_once()
            self.assertEqual(wave.waveInUnprepareHeader.call_count,20)
        self.assertEqual(len(set(queued)),20)
        self.assertEqual(sum(bool(chunk[0]) for chunk in chunks),4)
