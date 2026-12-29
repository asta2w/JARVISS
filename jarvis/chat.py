"""Janela de conversa e diagnóstico local. Nenhum texto da conversa vai para a telemetria."""
import json
import time
from collections import deque
from datetime import datetime
from threading import Thread
from PySide6.QtCore import Qt, QTimer, QRectF
from PySide6.QtGui import QColor, QPainter, QIcon, QPixmap, QPen
from PySide6.QtWidgets import (QWidget,QLabel,QFrame,QPushButton,QVBoxLayout,QHBoxLayout,
                              QTextEdit,QGridLayout,QStackedWidget,QSizePolicy)
from .visual import action, icon, Wave, emblem
from .desktop import Desktop, button, STYLE, LABELS, MINT, DIM, CORAL
from .session import Session
from .server import STATE, checked
from .overlay import MiniOverlay


SHEET=STYLE+"""
QWidget#workbench, QFrame#mainPane {background:#0c0e14;}
QFrame#header {background:#0c0e14;}
QFrame#rail { background:#12151e; border-left:1px solid #222632; }
QFrame#composer { background:#191c26; border:1px solid #383d50; border-radius:22px; }
QLabel#brand { font-weight:700; font-size:16px; letter-spacing:2px; }
QLabel#ready { color:#aeb5c8; font-size:13px; }
QLabel#intro {font-size:33px; font-weight:600; letter-spacing:-1px; color:#f5f7ff;}
QLabel#metric {font-family:Consolas; font-size:21px; font-weight:600;}
QLabel#section {font-size:11px; font-weight:600; color:#989fc4; letter-spacing:1.4px;}
QLabel#subtitle {font-size:14px; color:#9aaec3;}
QLabel#muted {color:#9199b0; font-size:12px;}
QPushButton {border-radius:10px; padding:8px 11px; background:#222633;}
QPushButton#chip {font-size:13px; color:#d4d8e5; padding:8px 14px; border-radius:17px; background:#141720; border:1px solid #272b39;}
QPushButton#chip:hover, QPushButton#toolbar:hover, QPushButton#icon:hover, QPushButton#toolbar:checked {background:#262b3b;}
QPushButton#toolbar {color:#cdd1df; background:transparent; padding:8px 11px; font-size:13px;}
QPushButton#accent {background:#a9b8ff;}
QPushButton#accent:hover {background:#c5cfff;}
QTextEdit#entry {padding:2px; font-size:16px; color:#f6f7ff; background:transparent;}
QTextEdit#conversation {font-size:16px; padding:0 10px;}
QTextEdit#log {font-size:13px; color:#adb6cf;}
QFrame#rule {background:#2a2e3d;}
QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical {background:transparent;}
QMenu {background:#191d28; border:1px solid #333949; padding:6px;}
QMenu::item:selected {background:#2b3043;}
"""


def label(text,kind="muted"):
    obj=QLabel(text,objectName=kind)
    obj.setTextFormat(Qt.TextFormat.PlainText)
    return obj


def rule():
    obj=QFrame(objectName="rule")
    obj.setFixedHeight(1)
    return obj


class Composer(QTextEdit):
    def __init__(self,send):
        super().__init__(objectName="entry")
        self.send=send
        self.setAcceptRichText(False)
        self.setPlaceholderText("Peça algo ao JARVIS…")
        self.setFixedHeight(54)
        self.setTabChangesFocus(True)

    def text(self):
        return self.toPlainText()

    def setText(self,value):
        self.setPlainText(value)

    def keyPressEvent(self,event):
        if event.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter) and not event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            if not event.isAutoRepeat():
                self.send()
            return
        super().keyPressEvent(event)


class Signal(QWidget):
    """Caracteres recebidos a cada 250 ms. Um evento de streaming pode conter vários tokens."""
    def __init__(self):
        super().__init__()
        self.setFixedHeight(60)
        self.reset()

    def reset(self):
        self.samples=deque([0]*46,maxlen=46)
        self.amount=0
        self.update()

    def sample(self):
        self.samples.append(self.amount)
        self.amount=0
        self.update()

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        width=self.width()/len(self.samples)
        peak=max(15,max(self.samples))
        for i,v in enumerate(self.samples):
            height=3+v*51/peak
            p.setBrush(QColor(MINT if v else "#334454"))
            p.drawRoundedRect(QRectF(i*width,self.height()-height-2,width-2,height),1.6,1.6)
        p.end()


def summarize(trace):
    rows=[e for e in trace if e["event"]=="usage"]
    dec=sum(r["decode_ms"] for r in rows)
    decoded=sum(r["rate"]*r["decode_ms"]/1000 if r.get("rate") is not None else r["outputs"] for r in rows)
    out=sum(r["outputs"] for r in rows)
    return {"inputs":sum(r['inputs'] for r in rows),"outputs":out,
            "tokens_s":round(decoded*1000/dec,2) if dec else None,
            "first_action_ms":next((r.get("elapsed_ms") for r in trace if r["event"]=="tool_end"
                                    and r["ok"] and r["tool"]!="inspect_window"),None),
            "first_text_ms":next((r["elapsed_ms"] for r in trace if r["event"]=="first_delta"),None),
            "calls":len(rows),"prompt_ms":round(sum(r["prompt_ms"] for r in rows),2),
            "tools":[{"name":r["tool"],"ms":r.get("ms"),"ok":r["ok"]} for r in trace if r["event"]=="tool_end"]}


def diagnostic(data):
    path=checked(STATE/"diagnostico.jsonl")
    if path.exists() and (path.stat().st_nlink>1 or path.stat().st_size>=2_000_000):
        return
    with path.open("a",encoding="utf8") as f:
        f.write(json.dumps({"at":datetime.now().isoformat(timespec="seconds"),**data},ensure_ascii=False)+"\n")


def delivery_label(result):
    if result.get("status")=="unconfirmed" or result.get("delivery")=="unconfirmed":
        return "Entrega não comprovada"
    if result.get("status")!="answered":
        return {"denied":"Permissão recusada","cancelled":"Cancelado",
                "vision_deferred":"Visão adiada"}.get(result.get("status"),"Interrompido")
    return "Etapas verificadas" if result.get("delivery")=="steps_verified" else "Resposta gerada"


class Chat(Desktop):
    def __init__(self,interrupted=0,auto=True):
        self.active=False
        self.preparing=False
        self.task_load=0
        super().__init__(interrupted)
        self.session=Session(auto_vision=True,selected_perception=True)
        self.session.perception=False
        self.foreground_pair=None
        self.compact=False
        self.tool_health={}
        self.overlay=MiniOverlay(self)
        self.preview_target=None
        self.preview_active=False
        self.preview_busy=False
        self.preview_generation=0
        self.preview_hash=None
        self.preview_changes=0
        self.live_timer=QTimer(self)
        self.live_timer.setInterval(1000)
        self.live_timer.timeout.connect(self.capture_live)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.sample)
        self.timer.start(250)
        if auto:
            QTimer.singleShot(65,self.warm)

    def layout_ui(self):
        self.setWindowFlags(Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground,False)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground,True)
        self.setObjectName("workbench")
        self.setStyleSheet(SHEET)
        self.setMinimumWidth(610)
        self.setMinimumHeight(480)
        self.setMaximumWidth(16777215)
        self.setWindowTitle("JARVIS  •  Conversa local")
        self.resize(1050,735)
        area=self.screen().availableGeometry()
        self.resize(min(self.width(),area.width()-50),min(self.height(),area.height()-68))
        self.move(area.center()-self.rect().center())
        main=QVBoxLayout(self)
        main.setContentsMargins(0,0,0,0)
        main.setSpacing(0)
        header=QFrame(objectName="header")
        head=QHBoxLayout(header)
        head.setContentsMargins(24,15,20,12)
        head.setSpacing(8)
        mark=emblem()
        self.setWindowIcon(QIcon(mark))
        logo=QLabel()
        logo.setPixmap(mark.scaled(34,34,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
        head.addWidget(logo)
        head.addWidget(label("JARVIS","brand"))
        head.addSpacing(10)
        self.dot=label("●")
        self.dot.setStyleSheet("color:#6ddcc4;font-size:11px")
        head.addWidget(self.dot)
        self.status=label("Pronto","ready")
        self.status.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        head.addWidget(self.status,1)
        head.addWidget(action("new",self.clear,"Nova conversa"))
        self.stats_btn=action("activity",self.toggle_stats,"Mostrar ou ocultar desempenho"," Atividade","toolbar")
        self.stats_btn.setCheckable(True)
        self.stats_btn.hide()
        self.compact_btn=action("screen",self.toggle_compact,"Mini janela flutuante")
        head.addWidget(self.compact_btn)
        self.opts=action("settings",self.menu,"Opções")
        head.addWidget(self.opts)
        main.addWidget(header)
        body=QHBoxLayout()
        body.setSpacing(0)
        main.addLayout(body,1)
        self.panel=QFrame(objectName="mainPane")
        body.addWidget(self.panel,1)
        center=QHBoxLayout(self.panel)
        center.setContentsMargins(20,0,20,0)
        column=QWidget()
        column.setMaximumWidth(800)
        center.addWidget(column)
        left=QVBoxLayout(column)
        left.setContentsMargins(0,0,0,22)
        left.setSpacing(9)
        self.pages=QStackedWidget()
        left.addWidget(self.pages,1)
        intro=QWidget()
        start=QVBoxLayout(intro)
        start.setContentsMargins(0,0,0,0)
        start.setSpacing(0)
        start.addStretch(4)
        self.wave=Wave()
        start.addWidget(self.wave,6)
        heading=label("Como posso ajudar?","intro")
        heading.setStyleSheet("font-size:32px;font-weight:600;color:#f5f7ff;letter-spacing:-0.8px")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        start.addWidget(heading)
        start.addSpacing(22)
        actions=QHBoxLayout()
        actions.setSpacing(9)
        actions.addStretch()
        for name,title,callback,color in [
            ("screen","Ver janela",self.sharing,"#63e4d7"),
            ("folder","Meus arquivos",lambda:self.suggest("O que há na minha pasta de trabalho?"),"#9aaaff"),
            ("apps","Aplicativos",lambda:self.suggest("Quais aplicativos estão abertos?"),"#c2a0fa")]:
            chip=action(name,callback,title," "+title,"chip",color,17)
            chip.setStyleSheet("""QPushButton{background:#151821;border:1px solid #2b303f;
                color:#d5d9e7;font-size:14px;padding:9px 15px;border-radius:18px;}
                QPushButton:hover{background:#222939;border-color:#494f68;}""")
            actions.addWidget(chip)
            if name=="screen": self.share_chip=chip
        actions.addStretch()
        start.addLayout(actions)
        start.addStretch(6)
        self.pages.addWidget(intro)
        self.output=QTextEdit(readOnly=True,objectName="conversation")
        self.output.document().setMaximumBlockCount(900)
        self.pages.addWidget(self.output)
        self.attachment=label("","ready")
        self.attachment.setWordWrap(True)
        self.attachment.hide()
        left.addWidget(self.attachment)
        self.preview_box=QFrame()
        self.preview_box.setStyleSheet("QFrame{background:#111722;border:1px solid #303b4e;border-radius:12px;}")
        preview_layout=QVBoxLayout(self.preview_box)
        preview_layout.setContentsMargins(10,7,10,9)
        preview_head=QHBoxLayout()
        self.preview_status=label("PRÉVIA DESATIVADA","section")
        preview_head.addWidget(self.preview_status,1)
        self.preview_stop=button("Parar prévia",self.stop_live_preview,kind="toolbar")
        preview_head.addWidget(self.preview_stop)
        preview_layout.addLayout(preview_head)
        self.preview_image=QLabel("Selecione uma janela e ative a prévia local.")
        self.preview_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_image.setMinimumHeight(100)
        self.preview_image.setMaximumHeight(230)
        self.preview_image.setStyleSheet("QLabel{background:#0a0e15;color:#8e9bb0;border:0;border-radius:7px;}")
        preview_layout.addWidget(self.preview_image)
        self.preview_box.hide()
        left.addWidget(self.preview_box)
        composer=QFrame(objectName="composer")
        box=QVBoxLayout(composer)
        box.setContentsMargins(14,9,10,9)
        box.setSpacing(3)
        self.entry=Composer(self.submit)
        box.addWidget(self.entry)
        controls=QHBoxLayout()
        box.addLayout(controls)
        self.share_btn=action("plus",self.sharing,"Compartilhar uma janela")
        controls.addWidget(self.share_btn)
        self.live_btn=button("Prévia ao vivo",self.toggle_live_preview,kind="toolbar")
        self.live_btn.setEnabled(False)
        controls.addWidget(self.live_btn)
        self.mic=action("mic",self.listen,"Ditar mensagem")
        controls.addWidget(self.mic)
        self.audio=button("Ler em voz alta",self.read,kind="toolbar")
        self.audio.hide()
        controls.addWidget(self.audio)
        controls.addStretch()
        self.pause_btn=button("Pausar",self.pause,kind="toolbar")
        self.pause_btn.hide()
        controls.addWidget(self.pause_btn)
        self.send=action("send",self.primary,"Enviar • Enter",kind="accent",color="#15182a",size=23)
        controls.addWidget(self.send)
        left.addWidget(composer)
        foot=label("Enter envia     ·     Shift + Enter quebra a linha     ·     Esc interrompe")
        foot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        left.addWidget(foot)
        self.rail=rail=QFrame(objectName="rail")
        rail.hide()
        rail.setFixedWidth(280)
        right=QVBoxLayout(rail)
        right.setSpacing(10)
        right.setContentsMargins(21,23,21,19)
        right.addWidget(label("DESEMPENHO","section"))
        self.engine_label=label("Motor em repouso","subtitle")
        right.addWidget(self.engine_label)
        self.world_label=label("Estado compartilhado - trabalho")
        self.world_label.setToolTip("Estado cognitivo persistente, compartilhado entre sessoes e modalidades.")
        right.addWidget(self.world_label)
        self.health=label("Ferramentas · aguardando catálogo")
        right.addWidget(self.health)
        self.graph=Signal()
        right.addWidget(self.graph)
        right.addWidget(label("Texto recebido   ·   caracteres / 250 ms"))
        right.addWidget(rule())
        grid=QGridLayout()
        grid.setVerticalSpacing(4)
        self.metrics={}
        for i,(name,title) in enumerate([("speed","Tokens/s"),("total","Tempo total"),("input","Entrada"),("out","Saída"),("first","Primeiro texto"),("load","Carga do motor")]):
            grid.addWidget(label(title),i//2*2,i%2)
            value=label("—","metric")
            if name=="input":
                value.setToolTip("Soma dos tokens de contexto por geração, inclusive os reaproveitados.")
            if name=="out":
                value.setToolTip("Inclui os tokens gerados para chamadas de ferramentas.")
            if name=="speed":
                value.setToolTip("Taxa de geração informada pelo motor, ponderada pelo tempo de geração.")
            self.metrics[name]=value
            grid.addWidget(value,i//2*2+1,i%2)
        right.addLayout(grid)
        right.addWidget(rule())
        right.addWidget(label("ATIVIDADE","section"))
        self.events=QTextEdit(readOnly=True,objectName="log")
        self.events.document().setMaximumBlockCount(120)
        self.events.setMinimumHeight(64)
        right.addWidget(self.events,1)

        body.addWidget(rail)
        self.entry.setFocus()

    def sight_target(self):
        # Only the explicitly confirmed preview window can be observed by the model.
        if self.session.perception and self.preview_active and not self.share:
            return self.preview_target
        return None

    def sharing(self):
        old_share=self.share
        super().sharing()
        if self.share is not old_share:
            self.stop_live_preview()
            self.preview_target=self.share[0] if self.share else None

    def toggle_sight(self):
        self.toggle_live_preview()

    def stop(self):
        self.stop_live_preview()
        self.preview_target=None
        super().stop()

    def pause(self):
        super().pause()
        if self.paused:
            self.stop_live_preview()
            self.preview_target=None

    def toggle_stats(self):
        if self.stats_btn.isChecked() and self.width()<835:
            self.resize(min(950,self.screen().availableGeometry().width()),self.height())
        self.rail.setVisible(self.stats_btn.isChecked())
        self.entry.setFocus()

    def showEvent(self,event):
        super().showEvent(event)
        try:
            import ctypes as c
            dark=c.c_int(1)
            for attr in (20,19):
                if c.windll.dwmapi.DwmSetWindowAttribute(c.c_void_p(int(self.winId())),attr,c.byref(dark),4)==0: break
        except (AttributeError,OSError): pass

    def changeEvent(self,event):
        super().changeEvent(event)
        from PySide6.QtCore import QEvent
        if (event.type()==QEvent.Type.WindowStateChange and self.isMinimized()
                and getattr(self,"preview_active",False) and not self.compact):
            self.stop_live_preview()

    def closeEvent(self,e):
        super().closeEvent(e)
        if e.isAccepted():
            self.timer.stop()
            self.stop_live_preview()
            self.overlay.hide()

    def toggle_live_preview(self):
        if self.preview_active:
            self.stop_live_preview()
            return
        if not self.preview_target:
            self.state("Compartilhe uma janela primeiro")
            return
        if not self.ask("Ativar prévia visual contínua? Apenas a janela escolhida será capturada e exibida localmente. O modelo pode analisar uma captura nova dessa janela quando você perguntar, mas não recebe imagens automaticamente. A captura para quando você desativar ou fechar o JARVIS."):
            return
        self.preview_active=True
        self.preview_hash=None
        self.preview_changes=0
        self.session.perception=True
        self.preview_generation+=1
        self.preview_box.show()
        self.preview_status.setText("● CAPTURA LOCAL ATIVA · "+self.preview_target.title[:55])
        self.live_btn.setText("Desativar prévia")
        self.preview_image.setText("Capturando janela…")
        self.live_timer.start()
        self.capture_live()

    def stop_live_preview(self):
        was_active=self.preview_active
        self.preview_active=False
        self.preview_hash=None
        self.preview_changes=0
        self.session.perception=False
        if was_active:
            # Revoke in-flight and queued grants before clearing the image.
            self.cancel.set()
            self.pending=type(self.pending)((item[0],item[1],None) for item in self.pending)
            self.session.navigation.clear()
            if not self.busy:
                self.session.server.close()
        self.preview_generation+=1
        self.live_timer.stop()
        self.preview_busy=False
        if hasattr(self,"preview_box"):
            self.preview_box.hide()
            self.preview_image.clear()
        if hasattr(self,"live_btn"):
            self.live_btn.setText("Prévia ao vivo")
        if hasattr(self,"preview_status"):
            self.preview_status.setText("PRÉVIA DESATIVADA")

    def capture_live(self):
        if not self.preview_active or self.preview_busy or not self.preview_target:
            return
        target=self.preview_target
        generation=self.preview_generation
        self.preview_busy=True
        def work():
            try:
                target.check()
                png=target.png()
                target.check()
                self.queue.put({"event":"live_frame","generation":generation,"png":png})
            except Exception as exc:
                self.queue.put({"event":"live_error","generation":generation,"text":str(exc)[:180]})
        Thread(target=work,daemon=True).start()

    def toggle_compact(self):
        if self.compact:
            self.show_full()
            return
        self.compact=True
        area=self.screen().availableGeometry()
        self.overlay.move(area.right()-self.overlay.width()-18,area.top()+18)
        self.hide()
        self.overlay.show()
        self.overlay.raise_()
        self.overlay.refresh()

    def show_full(self):
        self.compact=False
        self.overlay.hide()
        self.showNormal()
        self.show()
        self.raise_()
        self.activateWindow()

    def expand(self,show=True):
        if show and self.isMinimized():
            self.showNormal()

    def suggest(self,text):
        self.entry.setText(text)
        self.entry.setFocus()

    def line(self,*args,**kwargs):
        self.pages.setCurrentIndex(1)
        super().line(*args,**kwargs)

    def log(self,text):
        self.events.append(datetime.now().strftime("%H:%M:%S")+"   "+text)
        bar=self.events.verticalScrollBar()
        bar.setValue(bar.maximum())

    def user_line(self,text):
        self.active=True
        self.started=time.monotonic()
        self.task_load=0
        self.trace=[]
        self.graph.reset()
        for key in ("speed","first","input","out","total"):
            self.metrics[key].setText("—")
        self.pages.setCurrentIndex(1)
        self.message_header("Você","#b1baff",True)
        self.append(text+"\n")
        from PySide6.QtGui import QTextBlockFormat
        self.output.textCursor().setBlockFormat(QTextBlockFormat())
        self.log("Pedido recebido")

    def message_header(self,title,color,right=False):
        from PySide6.QtGui import QTextBlockFormat, QTextCharFormat, QTextCursor
        cursor=self.output.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        block=QTextBlockFormat()
        block.setAlignment(Qt.AlignmentFlag.AlignRight if right else Qt.AlignmentFlag.AlignLeft)
        block.setTopMargin(14)
        block.setBottomMargin(6)
        if not self.output.document().isEmpty(): cursor.insertBlock(block)
        else: cursor.setBlockFormat(block)
        style=QTextCharFormat()
        style.setFontPointSize(10)
        style.setFontWeight(600)
        style.setForeground(QColor(color))
        cursor.insertText(title,style)
        block.setTopMargin(0)
        block.setBottomMargin(3)
        cursor.insertBlock(block)
        self.output.setTextCursor(cursor)

    def bot_line(self):
        self.message_header("Jarvis",MINT)

    def sample(self):
        if self.active:
            self.graph.sample()
            self.metrics["total"].setText(f"{time.monotonic()-self.started:.2f} s")
        if not self.session.server.proc and not self.busy:
            self.engine_label.setText("Motor em repouso")

    def warm(self):
        if self.paused or self.busy or self.listening or self.closing:
            return
        self.preparing=True
        self.log("Iniciando motor local")
        self.engine_label.setText("Carregando…")
        super().warm()

    def state(self,text):
        super().state(text)
        if self.preparing:
            self.send.setText("↑")
            self.send.setToolTip("Enviar para a fila")
            self.send.setAccessibleName("Enviar para a fila")
        self.share_chip.setEnabled(self.share_btn.isEnabled())
        self.mic.setEnabled(not self.paused and (not self.busy or self.conversation))
        stop=(self.busy and not self.preparing) or self.listening
        self.send.setText("")
        self.send.setIcon(icon("stop" if stop else "send","#161a29"))
        self.send.setObjectName("stop" if stop else "accent")
        self.send.style().unpolish(self.send)
        self.send.style().polish(self.send)
        self.share_btn.setText("")
        self.share_btn.setIcon(icon("close" if self.share else "plus"))
        self.audio.setVisible(bool(self.last_answer) and not self.busy)
        self.pause_btn.setVisible(self.paused or stop)
        self.status.setToolTip(self.status.text())
        self.dot.setStyleSheet("font-size:11px;color:"+("#adadff" if self.busy else "#efbb80" if self.paused else "#6ddcc4"))
        if not self.share:
            self.attachment.hide()
        else:
            win,png,combined=self.share
            self.attachment.setText(("Imagem e controles" if combined else "Imagem" if png else "Controles")+"  ·  "+win.title[:60]+"   ·   − para remover")
            self.attachment.show()
        if hasattr(self,"overlay"):
            self.overlay.refresh()

    def listen(self):
        if self.conversation:
            self.conversation=False
            self.micstop.set()
            if self.listening and not self.busy:
                self.cancel.set()
            self.voice.stop()
            self.state("Conversa por voz encerrada")
            return
        if self.listening:
            self.micstop.set()
            self.state("Encerrando microfone…")
            return
        if self.busy or self.paused or self.closing:
            self.state("Aguarde a tarefa ou retome antes de falar")
            return
        self.conversation=True
        super().listen()
        if not self.listening:
            self.conversation=False
        else:
            self.state("Conversa contínua • fale naturalmente • clique para parar")

    def tick(self):
        playing=self.voice.proc
        super().tick()
        ended=playing is not None and self.voice.proc is None
        if ended and self.conversation and not self.busy and not self.listening and not self.paused and not self.closing:
            super().listen()
        if hasattr(self,"overlay") and self.overlay.isVisible():
            self.overlay.refresh()

    def submit(self):
        if len(self.entry.text())>8000:
            self.state("Limite de 8.000 caracteres")
            return
        super().submit()

    def primary(self):
        if self.preparing:
            self.submit()
        else:
            super().primary()

    def clear(self):
        super().clear()
        if not self.busy and not self.listening:
            self.active=False
            self.audio.hide()
            self.pages.setCurrentIndex(0)
            self.events.clear()
            self.tool_health.clear()
            self.health.setText("Ferramentas · aguardando catálogo")
            self.health.setToolTip("")
            self.graph.reset()
            for value in self.metrics.values():
                value.setText("—")
            self.entry.setFocus()

    def save_stats(self,data):
        try:
            diagnostic(data)
        except (ValueError,OSError):
            self.log("Diagnóstico não gravado")

    def handle(self,e):
        # Scope changes with each request. Keep no arguments, content or window names.
        if e["event"]=="world_state":
            scope=e.get("scope")
            self.world_label.setText("Cenario hipotetico - ferramentas bloqueadas" if scope=="scenario" else "Estado compartilhado - trabalho")
            self.world_label.setToolTip(f"Estado cognitivo persistente - {e.get('facts',0)} fatos ativos - {e.get('updates',0)} atualizacoes neste turno.")
        elif e["event"]=="world_scope_changed":
            scope=e.get("scope")
            self.world_label.setText("Cenario hipotetico - ferramentas bloqueadas" if scope=="scenario" else "Estado compartilhado - trabalho")
        elif e["event"]=="catalog":
            self.tool_health={name:"sem teste" for name in e["names"]}
        elif e["event"]=="tool_end" and e["tool"] in self.tool_health:
            self.tool_health[e["tool"]]="ok" if e["ok"] else "falhou ou foi recusada"
        if e["event"] in ("catalog","tool_end"):
            tested=list(self.tool_health.values())
            self.health.setText(f"{len(tested)} no escopo · {tested.count('ok')} ok · {tested.count('falhou ou foi recusada')} falhas/recusas")
            self.health.setToolTip("\n".join(f"{name} · {status}" for name,status in self.tool_health.items()))
        elif e["event"]=="context_revoked":
            self.tool_health.clear()
            self.health.setText("Ferramentas · contexto revogado")
            self.health.setToolTip("")
        kind=e["event"]
        if kind in ("live_frame","live_error"):
            if e.get("generation")!=self.preview_generation or not self.preview_active:
                return
            self.preview_busy=False
            if kind=="live_frame":
                from hashlib import sha256
                frame_hash=sha256(e["png"]).digest()
                if frame_hash==self.preview_hash:
                    return
                pix=QPixmap()
                if pix.loadFromData(e["png"],"PNG"):
                    self.preview_hash=frame_hash
                    self.preview_changes+=1
                    self.preview_image.setPixmap(pix.scaled(self.preview_image.size(),Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
                    self.preview_status.setText("● AO VIVO · "+self.preview_target.title[:55])
                else:
                    self.preview_status.setText("Falha ao decodificar imagem")
            else:
                self.preview_status.setText("Captura interrompida · "+e.get("text","erro"))
                self.stop_live_preview()
            return
        if kind=="ready":
            self.metrics["load"].setText(f"{e['ms']/1000:.2f} s")
            server=self.session.server
            self.engine_label.setText(("CPU econômica" if server.backend=="cpu" else "Vulkan")+"  ·  "+server.model+("  ·  visão" if e["visual"] else ""))
            if server.reason: self.log(server.reason)
            self.task_load=e["ms"]
            self.save_stats({"type":"start","backend":server.backend,"ctx":server.ctx,"model":server.model,"ms":e["ms"],"vision":e["visual"]})
            self.log("Motor pronto")
        elif kind=="priming":
            self.state("Preparando a conversa…")
        elif kind=="primed":
            self.log(f"Chat aquecido   ·   {e['ms']/1000:.2f} s")
            self.save_stats({"type":"prime","ms":e["ms"]})
        elif kind=="prime_failed":
            self.log("Aquecimento indisponível")
        elif kind=="warm":
            self.busy=self.preparing=False
            if self.cancel.is_set():
                self.session.server.close()
            if not e["ok"]:
                if self.pending:
                    self.paused=True
                    self.pause_btn.setText("Retomar")
                self.log(e["text"])
            self.state(e["text"] if not e["ok"] else "Pausado" if self.paused else "Pronto")
            return
        elif kind=="plan_blocked":
            self.log(f"Revendo caminho da etapa {e['step']+1}")
        elif kind=="replan":
            self.log("A interface mudou. Conferindo os controles novamente.")
        elif kind=="learning_unavailable":
            self.log("Rotina não registrada")
        elif kind=="tool_end":
            self.log(("✓ " if e["ok"] else "× ")+LABELS.get(e["tool"],e["tool"])+f"  {e.get('ms') or 0:.0f} ms")
        elif kind=="delta":
            self.graph.amount+=len(e["text"])
        elif kind=="first_delta" and self.metrics["first"].text()=="—":
            self.metrics["first"].setText(f"{(self.task_load+e['elapsed_ms'])/1000:.2f} s")
        elif kind=="usage":
            self.trace.append(e)
            stats=summarize(self.trace)
            self.metrics["out"].setText(str(stats["outputs"]))
            self.metrics["input"].setText(str(stats["inputs"]))
            if stats["tokens_s"]:
                self.metrics["speed"].setText(f"{stats['tokens_s']:.1f}")
            self.log(f"Geração {e['step']+1}   ·   {e['outputs']} tokens")
        elif kind=="result":
            self.active=False
            self.graph.sample()
            elapsed=round(1000*(time.monotonic()-self.started))
            self.metrics["total"].setText(f"{elapsed/1000:.2f} s")
            stats=summarize(e.get("trace",[]))
            if stats["first_action_ms"] is not None:
                stats["first_action_ms"]+=self.task_load
                self.log(f"Primeira ferramenta após a leitura   ·   {stats['first_action_ms']/1000:.2f} s")
            if stats["first_text_ms"] is not None:
                stats["first_text_ms"]+=self.task_load
            self.save_stats(dict(type="turn",delivery=e.get("delivery"),evidence=e.get("evidence_counts"),model=self.session.server.model,status=e["status"],total_ms=elapsed,load_ms=self.task_load,**stats))
            self.log(delivery_label(e))
        super().handle(e)
