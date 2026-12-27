"""Barra flutuante do Windows com conversa opt-in e percepção por pedido."""
import ctypes as c
from ctypes import wintypes as w
from PySide6.QtCore import Qt,QTimer,QSize
from .desktop import Desktop,STYLE
from .windows import USER
from .visual import icon
from .perception import foreground

VOICE_ID=937
SHOW_ID=938


class Companion(Desktop):
    def __init__(self,interrupted=0,auto=True):
        self.keys=[]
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
        self.mic.setToolTip("Conversa por voz • Ctrl + Alt + J • repita para parar")
        self.mic.setAccessibleName("Conversa por voz")
        self.entry.textChanged.connect(self.controls)
        self.controls()
        self.setMinimumWidth(420)
        self.resize(458,60 if not interrupted else 418)
        self.position()
        if auto:
            for ident,key,mods in ((VOICE_ID,0x4a,3),(SHOW_ID,0x4a,7)):
                if USER.RegisterHotKey(w.HWND(int(self.winId())),ident,mods|0x4000,key):
                    self.keys.append(ident)
            if VOICE_ID not in self.keys: self.mic.setToolTip("Atalho ocupado. Use o microfone da barra.")
            QTimer.singleShot(150,self.warm)

    def controls(self):
        self.send.setVisible(bool(self.entry.text()) or self.busy or self.listening)
        self.mic.setIcon(icon("stop","#ffab9e") if self.conversation else icon("mic","#9ff2de"))

    def toggle_sight(self):
        self.session.perception=not self.session.perception
        self.foreground_pair=None
        self.session.navigation.clear()
        self.pending=type(self.pending)((item[0],item[1],None) for item in self.pending)
        self.state("Leitura sob demanda" if self.session.perception else "Leitura desligada")

    def nativeEvent(self,kind,message):
        if bytes(kind) in (b"windows_generic_MSG",b"windows_dispatcher_MSG"):
            msg=w.MSG.from_address(int(message))
            if msg.message==0x0312 and msg.wParam in self.keys:
                if msg.wParam==VOICE_ID: QTimer.singleShot(0,self.listen)
                else: QTimer.singleShot(0,self.focus_entry)
                return True,0
        return super().nativeEvent(kind,message)

    def focus_entry(self):
        self.foreground_pair=foreground() or self.foreground_pair
        self.showNormal()
        self.raise_()
        self.activateWindow()
        self.entry.setFocus()

    def state(self,text):
        super().state(text)
        self.controls()
        self.mic.setEnabled(self.conversation or (not self.busy and not self.paused))
        if self.warming:
            self.send.hide()
            self.entry.setPlaceholderText("Preparando a conversa…")
        else:
            self.entry.setPlaceholderText("Ouvindo…  Esc para parar" if self.listening else "Converse com o JARVIS")

    def expand(self,show=True):
        if self.warming and show: return
        super().expand(show)
        if not show: self.resize(self.width(),60)

    def warm(self):
        if self.busy or self.listening or self.paused: return
        self.warming=True
        super().warm()

    def listen(self):
        if self.conversation:
            self.stop()
            return
        if self.busy or self.paused or self.listening or self.entry.text():
            self.expand()
            self.state("Aguarde ou termine o texto antes de falar")
            return
        self.conversation=True
        super().listen()

    def tick(self):
        if self.session.perception and not self.paused and not self.closing:
            pair=foreground()
            if pair: self.foreground_pair=pair
        playing=self.voice.proc
        super().tick()
        ended=playing is not None and self.voice.proc is None
        if ended and self.conversation and not self.closing and not self.busy and not self.paused:
            if playing.returncode or self.entry.text():
                self.conversation=False
                self.controls()
            elif not self.listening: super().listen()
        if not self.conversation and self.recognizer and not self.listening:
            self.recognizer.close()
            self.recognizer=None

    def handle(self,e):
        if e["event"] in ("mic_open","partial"):
            if self.listening and not self.cancel.is_set():
                self.state("Ouvindo • "+(e.get("text","Pause a fala para enviar • Esc interrompe")[-70:]))
            return
        if e["event"]=="warm":
            self.busy=self.warming=False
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
        if e["event"]=="tool_start" and e["tool"]=="observe_screen":
            self.expand()
        if e["event"]=="result" and e["status"]!="answered":
            self.conversation=False
        if e["event"]=="transcript" and self.conversation and self.entry.text():
            self.listening=False
            self.conversation=False
            self.state("Texto preservado. Conversa por voz encerrada.")
            return
        super().handle(e)

    def closeEvent(self,event):
        for key in self.keys: USER.UnregisterHotKey(w.HWND(int(self.winId())),key)
        self.keys.clear()
        super().closeEvent(event)
