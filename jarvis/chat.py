"""Janela de conversa e diagnóstico local. Nenhum texto da conversa vai para a telemetria."""
import json
import time
from collections import deque
from datetime import datetime
from PySide6.QtCore import Qt, QTimer, QRectF
from PySide6.QtGui import QColor, QPainter, QIcon, QPixmap, QPen
from PySide6.QtWidgets import (QWidget,QLabel,QFrame,QPushButton,QVBoxLayout,QHBoxLayout,
                              QTextEdit,QComboBox,QGridLayout,QStackedWidget,QSizePolicy)
from .desktop import Desktop, Orb, button, STYLE, LABELS, MINT, DIM, CORAL
from .session import Session
from .server import STATE, checked


SHEET=STYLE+"""
QWidget#workbench { background:#0e131b; }
QFrame#mainPane {background:#0e131b;}
QFrame#header { background:#131a24; border-bottom:1px solid #253142; }
QFrame#rail { background:#121923; border-left:1px solid #263241; }
QFrame#composer { background:#1b2533; border:1px solid #374659; border-radius:16px; }
QLabel#brand { font-weight:700; font-size:17px; letter-spacing:3px; }
QLabel#ready { color:#82ebd1; font-size:13px; }
QLabel#intro { font-size:25px; font-weight:600; }
QLabel#metric { font-family:Consolas; font-size:23px; font-weight:600; }
QLabel#section { font-size:11px; font-weight:600; color:#9bb1c6; letter-spacing:1.6px; }
QLabel#subtitle { font-size:14px; color:#9aaec3; }
QComboBox { background:#202c3b; border-radius:9px; padding:7px 12px; min-width:115px; }
QComboBox QAbstractItemView { background:#192332; selection-background-color:#32605c; }
QPushButton { border-radius:9px; padding:7px 10px; }
QPushButton#suggest { padding:10px 15px; text-align:left; background:#192332; }
QPushButton#suggest:hover { background:#23374a; }
QTextEdit#entry { padding:1px; font-size:16px; background:transparent; }
QTextEdit#conversation { font-size:16px; }
QTextEdit#log { font-size:13px; color:#aec0d5; }
QFrame#rule {background:#273343;}
QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical { background:transparent; }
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
        self.setPlaceholderText("Escreva uma mensagem…")
        self.setFixedHeight(62)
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


class Chat(Desktop):
    def __init__(self,interrupted=0,auto=True):
        self.active=False
        self.preparing=False
        self.task_load=0
        super().__init__(interrupted)
        self.session=Session(auto_vision=True)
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
        self.setMinimumWidth(845)
        self.setMinimumHeight(590)
        self.setMaximumWidth(16777215)
        self.setWindowTitle("JARVIS  •  Conversa local")
        self.resize(1110,746)
        area=self.screen().availableGeometry()
        self.resize(min(self.width(),area.width()-50),min(self.height(),area.height()-68))
        self.move(area.center()-self.rect().center())
        main=QVBoxLayout(self)
        main.setContentsMargins(0,0,0,0)
        main.setSpacing(0)
        header=QFrame(objectName="header")
        head=QHBoxLayout(header)
        head.setContentsMargins(21,12,24,12)
        head.setSpacing(13)
        self.orb=Orb(self)
        self.setWindowIcon(QIcon(self.orb.grab()))
        self.orb.setToolTip("Arraste para mover")
        head.addWidget(self.orb)
        head.addWidget(label("JARVIS","brand"))
        self.status=label("Pronto","ready")
        self.status.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        head.addWidget(self.status,1)
        self.choice=QComboBox()
        self.choice.addItems(["Qwen 3.5  ·  4B","Qwen 3.5  ·  2B"])
        self.choice.setToolTip("4B recomendado • 2B experimental")
        self.choice.currentIndexChanged.connect(self.switch_model)
        head.addWidget(self.choice)
        head.addWidget(button("Memória",self.memory))
        self.opts=button("•••",self.menu,"Opções","icon")
        head.addWidget(self.opts)
        main.addWidget(header)
        body=QHBoxLayout()
        body.setSpacing(0)
        main.addLayout(body,1)
        self.panel=QFrame(objectName="mainPane")
        body.addWidget(self.panel,1)
        left=QVBoxLayout(self.panel)
        left.setContentsMargins(24,18,24,17)
        self.pages=QStackedWidget()
        left.addWidget(self.pages,1)
        intro=QWidget()
        start=QVBoxLayout(intro)
        start.setContentsMargins(15,0,15,0)
        start.addStretch()
        heading=label("Como posso ajudar?","intro")
        heading.setStyleSheet("font-size:27px;font-weight:600;color:#e4effa")
        start.addWidget(heading)
        hint=label("Converse, consulte seus arquivos ou compartilhe uma janela.","subtitle")
        hint.setStyleSheet("font-size:15px;color:#9aaec3")
        hint.setWordWrap(True)
        start.addWidget(hint)
        start.addSpacing(15)
        for phrase in ["Quanta memória está livre agora?","Quais aplicativos estão abertos?","O que há na pasta de trabalho?"]:
            example=button(phrase,lambda t=phrase:self.suggest(t),kind="suggest")
            example.setStyleSheet("QPushButton {font-size:14px;padding:13px 17px;text-align:left;background:#1a2533;} QPushButton:hover {background:#264255;}")
            start.addWidget(example)
        start.addStretch()
        self.pages.addWidget(intro)
        self.output=QTextEdit(readOnly=True,objectName="conversation")
        self.output.document().setMaximumBlockCount(900)
        self.pages.addWidget(self.output)
        self.attachment=label("","ready")
        self.attachment.setWordWrap(True)
        self.attachment.hide()
        left.addWidget(self.attachment)
        composer=QFrame(objectName="composer")
        box=QVBoxLayout(composer)
        box.setContentsMargins(14,9,10,9)
        box.setSpacing(3)
        self.entry=Composer(self.submit)
        box.addWidget(self.entry)
        controls=QHBoxLayout()
        box.addLayout(controls)
        self.share_btn=button("＋",self.sharing,"Compartilhar uma janela • um pedido","icon")
        controls.addWidget(self.share_btn)
        self.mic=button("",self.listen,"Ditar • clique novamente para terminar","icon")
        self.mic.setStyleSheet("font-family:'Segoe MDL2 Assets';font-size:17px")
        controls.addWidget(self.mic)
        self.audio=button("Ler em voz alta",self.read)
        controls.addWidget(self.audio)
        controls.addStretch()
        self.pause_btn=button("Pausar",self.pause)
        controls.addWidget(self.pause_btn)
        self.send=button("↑",self.primary,"Enviar • Enter","accent")
        controls.addWidget(self.send)
        left.addWidget(composer)
        left.addWidget(label("Enter envia    ·    Shift + Enter quebra linha    ·    Esc interrompe"))
        rail=QFrame(objectName="rail")
        rail.setFixedWidth(303)
        right=QVBoxLayout(rail)
        right.setSpacing(10)
        right.setContentsMargins(21,23,21,19)
        right.addWidget(label("DESEMPENHO","section"))
        self.engine_label=label("Motor em repouso","subtitle")
        right.addWidget(self.engine_label)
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
        right.addWidget(button("Nova conversa",self.clear))
        body.addWidget(rail)
        self.entry.setFocus()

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
        self.task_load=0
        self.trace=[]
        self.graph.reset()
        for key in ("speed","first","input","out","total"):
            self.metrics[key].setText("—")
        self.line("VOCÊ","#94acc7",True)
        self.append("\n"+text+"\n")
        self.log("Pedido recebido")

    def bot_line(self):
        self.line("JARVIS",MINT,True)
        self.append("\n")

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

    def switch_model(self,index):
        if not self.busy:
            self.select(("4B","2B")[index])
            self.warm()

    def state(self,text):
        super().state(text)
        self.choice.setEnabled(not self.busy and not self.listening and not self.paused)
        if self.preparing:
            self.send.setText("↑")
            self.send.setToolTip("Enviar para a fila")
        if not self.share:
            self.attachment.hide()
        else:
            win,png,combined=self.share
            self.attachment.setText(("Imagem e controles" if combined else "Imagem" if png else "Controles")+"  ·  "+win.title[:60]+"   ·   − para remover")
            self.attachment.show()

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
            self.pages.setCurrentIndex(0)
            self.events.clear()
            self.graph.reset()
            for value in self.metrics.values():
                value.setText("—")
            self.entry.setFocus()

    def select(self,model):
        super().select(model)
        self.choice.blockSignals(True)
        self.choice.setCurrentIndex(0 if self.model=="4B" else 1)
        self.choice.blockSignals(False)

    def save_stats(self,data):
        try:
            diagnostic(data)
        except (ValueError,OSError):
            self.log("Diagnóstico não gravado")

    def handle(self,e):
        kind=e["event"]
        if kind=="ready":
            self.metrics["load"].setText(f"{e['ms']/1000:.2f} s")
            self.engine_label.setText("Vulkan   ·   "+("texto e visão" if e["visual"] else "texto"))
            self.task_load=e["ms"]
            self.save_stats({"type":"start","model":self.model,"ms":e["ms"],"vision":e["visual"]})
            self.log("Motor pronto")
        elif kind=="priming":
            self.state("Preparando o primeiro turno…")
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
                self.pending.clear()
                self.line(e["text"],CORAL)
            self.state("Pausado" if self.paused else "Pronto" if e["ok"] else "Carga interrompida")
            return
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
            self.save_stats(dict(type="turn",model=self.model,status=e["status"],total_ms=elapsed,load_ms=self.task_load,**stats))
            self.log("Concluído" if e["status"]=="answered" else "Interrompido")
        super().handle(e)
