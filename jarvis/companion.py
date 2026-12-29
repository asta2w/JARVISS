"""Barra local com ativação por voz e percepção sob demanda."""
from PySide6.QtCore import Qt,QTimer,QSize
from PySide6.QtWidgets import QLabel
import time
from .desktop import Desktop,STYLE
from .visual import icon
from .perception import foreground
from .wake import Standby
from .chat import diagnostic,summarize


class Companion(Desktop):
    def __init__(self,interrupted=0,auto=True):
        self.handsfree=auto
        self.standby=None
        self.task_load=0
        self.retiring=None
        self.wake_ready=auto
        self.warming=False
        super().__init__(interrupted)
        self.session.auto_vision=True
        self.session.server.auto_vision=True
        self.session.perception=True
        self.foreground_pair=foreground()
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setWindowTitle("JARVIS • Assistente local")
        self.status.setText("Pronto")
        self.entry.setPlaceholderText("Converse com o JARVIS")
        self.output.setPlaceholderText("O JARVIS pode ler a janela em uso quando necessário. Esc interrompe.")
        self.setStyleSheet(STYLE+"""
            QFrame#pill {background:#191c26;border:1px solid #414859;border-radius:26px;}
            QFrame#panel {background:#11141c;border:1px solid #333a4c;}
            QLineEdit {font-size:15px;padding-left:8px;}
            QPushButton#icon:hover {background:#30364a;}
        """)
        self.orb.setFixedSize(43,44)
        self.orb.parentWidget().setFixedHeight(54)
        self.share_btn.hide()
        self.mic.setText("")
        self.mic.setIcon(icon("mic","#9ff2de"))
        self.mic.setIconSize(QSize(20,20))
        self.mic.setToolTip("Ativar ou silenciar microfone")
        self.mic.setAccessibleName("Conversa por voz")
        self.entry.textChanged.connect(self.controls)
        self.controls()
        self.caption=QLabel()
        self.caption.setTextFormat(Qt.TextFormat.PlainText)
        self.caption.setFixedHeight(30)
        self.caption.setMinimumWidth(0)
        self.caption.setStyleSheet("background:#191c26;color:#bdeee4;border-radius:12px;padding:0 12px")
        self.layout().insertWidget(1,self.caption)
        self.caption.hide()
        self.setMinimumWidth(420)
        self.resize(458,60 if not interrupted else 418)
        self.position()
        if auto:
            QTimer.singleShot(150,self.warm)

    def controls(self):
        self.send.setVisible(bool(self.entry.text()) or self.busy or self.listening)
        if self.conversation:
            self.mic.setToolTip("Encerrar conversa e silenciar microfone")
        self.mic.setIcon(icon("stop","#ffab9e") if self.conversation else icon("mic","#7df4ce" if self.handsfree else "#9196a2"))
        if self.entry.text() and self.standby: self.disarm()

    def toggle_sight(self):
        self.session.perception=not self.session.perception
        self.foreground_pair=None
        self.session.navigation.clear()
        self.pending=type(self.pending)((item[0],item[1],None) for item in self.pending)
        self.state("Leitura sob demanda" if self.session.perception else "Leitura desligada")

    def disarm(self):
        if self.standby:
            self.retiring=self.standby.thread
            self.standby.stop.set()
            self.standby=None
        self.entry.setPlaceholderText("Digite seu pedido")

    def arm(self):
        if self.standby or not self.handsfree or not self.wake_ready or self.conversation: return
        if (self.busy and not self.warming) or self.listening or self.pending or self.voice.proc or self.paused or self.closing or self.entry.text(): return
        if self.retiring and self.retiring.is_alive(): return
        self.retiring=None
        self.standby=Standby(self.queue)
        self.entry.setPlaceholderText("Diga “Assistente” ou digite…")
        self.mic.setToolTip("Microfone ativo • clique para silenciar")
        self.mic.setIcon(icon("mic","#7df4ce"))
        self.standby.thread.start()

    def submit(self):
        if self.entry.text().strip():
            self.disarm()
            if self.listening:
                self.stop()
                self.typed_after_audio=True
                return
        super().submit()

    def stop(self):
        self.handsfree=False
        self.typed_after_audio=False
        self.disarm()
        super().stop()

    def user_line(self,text):
        self.task_load=0
        self.partial_answer=""
        super().user_line(text)
        self.preview(text)

    def save_stats(self,data):
        try: diagnostic(dict(data,interface="barra"))
        except (OSError,ValueError): pass

    def state(self,text):
        super().state(text)
        self.controls()
        self.mic.setEnabled(self.handsfree or self.conversation or (not self.busy and not self.paused))
        if not self.handsfree:
            self.mic.setToolTip("Microfone desligado • clique para ativar")
        if self.warming:
            self.send.hide()
            self.entry.setPlaceholderText("Preparando… Diga “Assistente” ou digite" if self.standby else "Preparando a conversa…")
        elif self.standby:
            self.entry.setPlaceholderText("Diga “Assistente” ou digite…")
        else:
            self.entry.setPlaceholderText("Ouvindo…  Esc para parar" if self.listening else "Converse com o JARVIS")

    def clear(self):
        if not self.busy and not self.listening:
            self.partial_answer=""
            self.preview("")
        super().clear()

    def reveal_request(self):
        # Only the orb or menu opens the transcript.
        pass

    def preview(self,text):
        if self.panel.isVisible(): return
        text=" ".join(text.split())
        self.caption.setText(self.caption.fontMetrics().elidedText(
            text,Qt.TextElideMode.ElideRight,max(80,self.width()-40)))
        self.caption.setVisible(bool(text))
        self.layout().activate()
        self.resize(self.width(),97 if text else 60)

    def expand(self,show=True):
        if hasattr(self,"caption"): self.caption.hide()
        if self.warming and show: return
        super().expand(show)
        if not show: self.resize(self.width(),60)

    def warm(self):
        if self.busy or self.listening or self.paused: return
        self.warming=True
        super().warm()

    def listen(self):
        if self.conversation or self.handsfree:
            if self.conversation: self.stop()
            else:
                self.handsfree=False
                self.disarm()
                self.controls()
            self.mic.setToolTip("Microfone desligado • clique para ativar")
            return
        if self.busy or self.paused or self.listening or self.entry.text():
            self.expand()
            self.state("Aguarde ou termine o texto antes de falar")
            return
        self.handsfree=True
        self.wake_ready=True
        self.conversation=True
        super().listen()

    def tick(self):
        if self.session.perception and not self.paused and not self.closing:
            pair=foreground()
            if pair: self.foreground_pair=pair
        if self.standby and (self.paused or (self.busy and not self.warming) or self.voice.proc or self.closing):
            self.disarm()
        playing=self.voice.proc
        super().tick()
        ended=playing is not None and self.voice.proc is None
        if ended and self.conversation and not self.closing and not self.busy and not self.paused:
            if playing.returncode or self.entry.text():
                self.conversation=False
                self.controls()
            elif not self.listening: super().listen()
        self.arm()
        if not self.conversation and self.recognizer and not self.listening:
            self.recognizer.close()
            self.recognizer=None

    def handle(self,e):
        kind=e["event"]
        if kind in ("wake","wake_error"):
            if not self.standby or e["source"] is not self.standby: return
            self.disarm()
            if kind=="wake_error":
                self.handsfree=False
                self.controls()
                self.entry.setPlaceholderText("Microfone indisponível • digite aqui")
                return
            if (self.busy and not self.warming) or self.entry.text() or self.paused or self.closing or not self.handsfree: return
            self.conversation=True
            if e["request"]:
                self.entry.setText(e["request"])
                self.submit()
            elif self.warming: self.conversation=False
            else: super().listen()
            return
        if kind=="ready":
            if not self.warming: self.task_load=e["ms"]
            self.save_stats(dict(type="start",backend=self.session.server.backend,model=self.session.server.model,
                                 vision=e["visual"],ms=e["ms"]))
        elif kind=="primed":
            self.save_stats(dict(type="prime",ms=e["ms"]))
        elif kind=="result":
            stats=summarize(e.get("trace",[]))
            for key in ("first_text_ms","first_action_ms"):
                if stats[key] is not None: stats[key]+=self.task_load
            self.save_stats(dict(type="turn",delivery=e.get("delivery"),evidence=e.get("evidence_counts"),load_ms=self.task_load,voice=self.conversation,model=self.session.server.model,backend=self.session.server.backend,
                         status=e["status"],total_ms=round(1000*(time.monotonic()-self.started)),**stats))
        if e["event"] in ("mic_open","partial"):
            if self.listening and not self.cancel.is_set():
                self.state("Ouvindo • "+(e.get("text","Pause a fala para enviar • Esc interrompe")[-70:]))
            return
        if e["event"]=="warm":
            self.busy=self.warming=False
            self.wake_ready=e["ok"] and not self.cancel.is_set()
            if not self.wake_ready: self.disarm()
            if self.cancel.is_set(): self.session.server.close()
            if not e["ok"]:
                if self.pending:
                    self.paused=True
                    self.pause_btn.setText("Retomar")
                self.expand()
                self.line(e["text"])
            self.state("Pronto" if e["ok"] else "Preparação interrompida")
            if self.pending and not self.paused: self.expand()
            return
        if e["event"]=="result" and e["status"]!="answered":
            self.conversation=False
        if kind=="transcript" and getattr(self,"typed_after_audio",False):
            self.listening=False
            self.typed_after_audio=False
            self.submit()
            return
        if e["event"]=="transcript" and self.conversation and self.entry.text():
            self.listening=False
            self.conversation=False
            self.state("Texto preservado. Conversa por voz encerrada.")
            return
        super().handle(e)
        if kind in ("context_revoked","world_scope_changed"):
            self.partial_answer=""
            self.preview("")
        elif kind=="delta" and not self.cancel.is_set():
            self.partial_answer=(getattr(self,"partial_answer","")+e["text"])[-65:]
            self.preview(self.partial_answer)
        elif kind=="result":
            self.preview(e.get("answer") or self.status.text())
        elif kind in ("inference_start","tool_start","loading","approval"):
            self.preview(self.status.text())

    def closeEvent(self,event):
        self.disarm()
        super().closeEvent(event)
