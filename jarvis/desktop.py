"""Barra local. A thread gráfica nunca espera pelo modelo ou pelo microfone."""
from collections import deque
from queue import Queue, Empty
from threading import Event, Thread
import math
import time

from PySide6.QtCore import Qt, QTimer, QPointF, QRectF
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap, QKeySequence, QShortcut, QTextCursor, QTextCharFormat
from PySide6.QtWidgets import (QApplication, QWidget, QFrame, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QTextEdit, QMenu, QDialog, QListWidget, QInputDialog,
    QMessageBox, QSizeGrip)
from .session import Session, storage
from .tools import system_info
from .voice import Voice
from .listen import record, recognize
from .windows import windows


STYLE="""
QWidget { font-family:'Segoe UI'; font-size:14px; color:#f1f5fd; }
QFrame#pill, QFrame#panel, QMenu, QDialog { background:#141a25; border:1px solid #354051; }
QFrame#pill { border-radius:31px; }
QFrame#panel { border-radius:19px; }
QLineEdit, QTextEdit { background:transparent; border:0; selection-background-color:#285d65; }
QLineEdit { font-size:16px; padding:4px; }
QTextEdit { font-size:15px; }
QLabel#muted { color:#aab8ce; font-size:12px; }
QLabel#title { color:#89f2d5; font-size:12px; font-weight:700; letter-spacing:2px; }
QPushButton { background:#202a39; border:0; border-radius:13px; padding:6px 11px; font-size:13px; }
QPushButton:hover { background:#303e54; }
QPushButton:disabled { color:#768294; }
QPushButton#icon { background:transparent; font-size:19px; border-radius:18px; padding:0; }
QPushButton#icon:hover { background:#2b3647; }
QPushButton#accent { background:#7debcf; color:#132422; border-radius:20px; font-size:23px; padding:0; }
QPushButton#accent:hover { background:#a6f8e2; }
QPushButton#stop { background:#ff9e93; color:#321818; font-size:18px; border-radius:20px; padding:0; }
QMenu { padding:6px; }
QMenu::item { padding:8px 22px; border-radius:6px; }
QMenu::item:selected { background:#2a394d; }
QMenu::separator { height:1px; background:#334153; margin:4px; }
QListWidget,QDialog QLineEdit,QDialog QPlainTextEdit,QDialog QTextEdit {
  border:1px solid #354051; background:#0e141f; padding:8px; color:#eff3ff;
  selection-background-color:#3e5389; selection-color:#ffffff; border-radius:7px;
}
QListWidget::item { padding:8px; }
QListWidget::item:selected { background:#334370; color:#ffffff; }
QScrollBar:vertical { width:6px; background:transparent; }
QScrollBar::handle:vertical { background:#476074; border-radius:3px; min-height:20px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
"""
MINT="#83edd0"
DIM="#9bafc7"
CORAL="#ffaea4"
LABELS={"search_wikipedia":"Pesquisando no Brave","follow_article":"Abrindo artigo","read_browser":"Lendo a página",
        "observe_screen":"Lendo janela","start_plan":"Criar plano","revise_plan":"Revisar plano","update_plan":"Registrar progresso","get_plan":"Consultar plano","point_control":"Apontar com o mouse","adapt_style":"Estilo de resposta","locate_control":"Localizar controle","attach_window":"Conectar janela","append_text":"Acrescentar texto","local_time":"Relógio","system_info":"Sistema","list_files":"Pasta local",
        "read_text":"Leitura de arquivo","search_memory":"Memória","remember":"Salvar memória","revise_memory":"Revisar memória",
        "search_research":"Pesquisa local","list_apps":"Aplicativos","activate_app":"Ativar aplicativo",
        "save_note":"Nova nota","inspect_window":"Ler janela","change_control":"Alterar controle"}


def button(label,slot,tip="",kind=""):
    b=QPushButton(label)
    if kind:
        b.setObjectName(kind)
        if kind in ("icon","accent","stop"):
            side=36 if kind=="icon" else 40
            b.setFixedSize(side,side)
    b.setToolTip(tip or label)
    b.setAccessibleName(tip or label)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.clicked.connect(lambda checked=False:slot())
    return b


class Orb(QWidget):
    def __init__(self,owner):
        super().__init__()
        self.owner=owner
        self.setFixedSize(43,44)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setToolTip("Arraste para mover • Clique para abrir a conversa")
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(180)

    def mousePressEvent(self,e):
        self.origin=e.globalPosition().toPoint()
        self.anchor=self.owner.pos()

    def mouseMoveEvent(self,e):
        self.owner.move(self.anchor+e.globalPosition().toPoint()-self.origin)

    def mouseReleaseEvent(self,e):
        if (e.globalPosition().toPoint()-self.origin).manhattanLength()<4:
            self.owner.expand(not self.owner.panel.isVisible())

    def paintEvent(self,e):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        t=time.monotonic()
        color=QColor(CORAL if self.owner.listening else MINT)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#203e40"))
        p.drawEllipse(QRectF(2,2,39,39))
        p.setPen(QPen(color,1.65))
        p.drawArc(QRectF(2,2,39,39),int((t*135 if self.owner.busy else 42)*16),237*16)
        p.translate(0,1.5*math.sin(3*t))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color)
        p.drawRoundedRect(QRectF(8,13,27,18),8,8)
        p.setBrush(QColor("#102628"))
        height=2 if t%4.7<.22 else 8
        for x in (15,24):
            p.drawRoundedRect(QRectF(x,22-height/2,4,height),2,2)
        p.end()


class Desktop(QWidget):
    def __init__(self,interrupted=0):
        self.app=QApplication.instance() or QApplication([])
        super().__init__()
        self.setWindowTitle("JARVIS Local")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint|Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(STYLE)
        self.session=Session()
        self.voice=Voice()
        self.queue=Queue()
        self.pending=deque()
        self.cancel=Event()
        self.micstop=Event()
        self.busy=self.listening=self.paused=self.closing=self.speak=False
        self.current=None
        self.conversation=False
        self.recognizer=None
        self.foreground_pair=None
        self.share=None
        self.last_answer=""
        self.next_check=0
        self.layout_ui()
        self.clock=QTimer(self)
        self.clock.timeout.connect(self.tick)
        self.clock.start(120)
        QShortcut(QKeySequence("Escape"),self,activated=self.stop)
        if interrupted:
            self.line("Sessão anterior interrompida. Nenhuma ação foi repetida.",CORAL)
            self.expand(True)

    def layout_ui(self):
        self.setMinimumWidth(505)
        self.setMaximumWidth(950)
        outer=QVBoxLayout(self)
        outer.setContentsMargins(3,3,3,3)
        outer.setSpacing(7)
        pill=QFrame(objectName="pill")
        pill.setFixedHeight(64)
        row=QHBoxLayout(pill)
        row.setContentsMargins(11,5,14,5)
        row.setSpacing(4)
        self.orb=Orb(self)
        row.addWidget(self.orb)
        self.entry=QLineEdit()
        self.entry.setPlaceholderText("Pergunte ou peça algo ao JARVIS")
        self.entry.setMaxLength(4000)
        self.entry.returnPressed.connect(self.submit)
        row.addWidget(self.entry,1)
        self.mic=button("",self.listen,"Falar por até 8 segundos","icon")
        self.mic.setStyleSheet("font-family:'Segoe MDL2 Assets';font-size:17px")
        row.addWidget(self.mic)
        self.share_btn=button("＋",self.sharing,"Compartilhar uma janela uma vez","icon")
        row.addWidget(self.share_btn)
        self.send=button("↑",self.primary,"Enviar • Enter","accent")
        row.addWidget(self.send)
        self.opts=button("•••",self.menu,"Opções e memória","icon")
        self.opts.setStyleSheet("font-size:14px")
        row.addWidget(self.opts)
        row.addWidget(button("×",self.close,"Fechar o JARVIS","icon"))
        outer.addWidget(pill)
        self.panel=QFrame(objectName="panel")
        layout=QVBoxLayout(self.panel)
        layout.setContentsMargins(19,13,15,13)
        head=QHBoxLayout()
        head.addWidget(QLabel("JARVIS",objectName="title"))
        self.status=QLabel("Local   ·   Qwen 4B",objectName="muted")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setMinimumWidth(0)
        head.addWidget(self.status,1)
        head.addWidget(button("−",lambda:self.expand(False),"Recolher","icon"))
        layout.addLayout(head)
        self.output=QTextEdit(readOnly=True)
        self.output.document().setMaximumBlockCount(800)
        self.output.setPlaceholderText("Sua conversa aparece aqui. Use + para compartilhar uma janela.")
        layout.addWidget(self.output,1)
        foot=QHBoxLayout()
        self.pause_btn=button("Pausar",self.pause)
        foot.addWidget(self.pause_btn)
        self.audio=button("Ler em voz alta",self.read)
        foot.addWidget(self.audio)
        foot.addStretch()
        foot.addWidget(button("Limpar",self.clear))
        foot.addWidget(QSizeGrip(self))
        layout.addLayout(foot)
        outer.addWidget(self.panel,1)
        self.panel.hide()
        self.resize(655,70)
        self.position()
    def position(self):
        area=self.screen().availableGeometry()
        self.move(area.center().x()-self.width()//2,area.top()+22)

    def expand(self,show=True):
        self.panel.setVisible(show)
        self.layout().activate()
        area=self.screen().availableGeometry()
        h=min(423,area.height()-32) if show else 70
        self.resize(self.width(),h)
        if self.y()+h>area.bottom():
            self.move(self.x(),max(area.top(),area.bottom()-h-8))

    def append(self,text,color="#edf3fc",bold=False):
        cur=self.output.textCursor()
        cur.movePosition(QTextCursor.MoveOperation.End)
        fmt=QTextCharFormat()
        fmt.setForeground(QColor(color))
        fmt.setFontWeight(650 if bold else 400)
        cur.insertText(text,fmt)
        self.output.setTextCursor(cur)
        self.output.ensureCursorVisible()

    def line(self,text,color=DIM,bold=False):
        self.append(("\n" if not self.output.document().isEmpty() else "")+text,color,bold)

    def state(self,text):
        extra=f"   ·   {len(self.pending)} na fila" if self.pending else ""
        self.status.setText(text+extra)
        running=self.busy or self.listening
        self.send.setText("■" if running else "↑")
        self.send.setToolTip("Parar • Esc" if running else "Enviar • Enter")
        self.send.setAccessibleName(self.send.toolTip())
        self.send.setObjectName("stop" if running else "accent")
        self.send.style().unpolish(self.send)
        self.send.style().polish(self.send)
        self.share_btn.setEnabled(not running and not self.paused)
        self.mic.setEnabled(not self.busy and not self.paused)
        self.pause_btn.setEnabled(not self.listening)
        self.entry.setEnabled(not self.paused)

    def primary(self):
        if self.busy or self.listening:
            self.stop()
        else:
            self.submit()

    def sight_target(self):
        if self.session.perception and not self.share:
            from .perception import foreground,pin
            return pin(foreground() or self.foreground_pair)
        return None

    def reveal_request(self):
        self.expand()

    def submit(self):
        text=self.entry.text().strip()
        if not text or self.listening or self.paused:
            return
        self.reveal_request()
        if len(self.pending)>=4:
            self.state("Fila cheia")
            return
        self.entry.clear()
        target=self.sight_target()
        self.pending.append((text,self.share,target))
        self.share=None
        self.share_btn.setText("＋")
        if self.busy:
            self.state("Trabalhando")
        else:
            self.next_task()

    def warm(self):
        if self.busy or self.listening or self.paused:
            return
        self.expand()
        self.busy=True
        self.current=""
        self.cancel=Event()
        self.state("Iniciando…")
        def work():
            try:
                self.session.server.start(self.cancel)
                self.queue.put({"event":"ready","ms":self.session.server.load_ms,"visual":bool(self.session.server.vision)})
                if self.session.auto_vision and not self.pending and not self.cancel.is_set():
                    self.queue.put({"event":"priming"})
                    start=time.monotonic()
                    try:
                        self.session.prime(self.cancel,self.queue.put)
                        self.queue.put({"event":"primed","ms":round(1000*(time.monotonic()-start))})
                    except Exception:
                        if self.cancel.is_set():
                            raise InterruptedError()
                        self.queue.put({"event":"prime_failed"})
                self.session.last=time.monotonic()
                text="Modelo pronto"
            except InterruptedError:
                text="Preparação cancelada"
            except Exception as err:
                text=str(err)
            self.queue.put({"event":"warm","text":text,"ok":text=="Modelo pronto"})
        Thread(target=work,daemon=True).start()

    def user_line(self,text):
        self.line("Você   "+text,"#d3deef",True)

    def next_task(self):
        if not self.pending or self.busy or self.listening or self.paused or self.closing:
            return
        self.voice.stop()
        self.audio.setText("Ler em voz alta")
        text,share,*scope=self.pending.popleft()
        self.current=text
        self.busy=True
        self.clock.setInterval(30)
        self.cancel=Event()
        self.user_line(text)
        self.state("Analisando")
        self.started=time.monotonic()
        self.had_delta=False
        self.tool_name=""
        def work():
            try:
                win,png,combined=share or (None,None,False)
                result=self.session.run(text,self.queue.put,self.cancel,
                                        window=win,png=png,combined=combined,approve=self.approve,target=scope[0] if scope else None)
            except Exception as exc:
                result={"status":"error","answer":str(exc) or type(exc).__name__}
            self.queue.put({"event":"result",**result})
        Thread(target=work,daemon=True).start()

    def approve(self,prompt):
        ok=Event()
        answer=[]
        self.queue.put({"event":"approval","prompt":prompt,"done":ok,"answer":answer})
        while not ok.wait(.1):
            if self.cancel.is_set():
                return False
        return bool(answer and answer[0] and not self.cancel.is_set())

    def ask(self,text):
        box=QMessageBox(self)
        box.setWindowTitle("JARVIS • Confirmar ação")
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText(text)
        box.setStandardButtons(QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)
        box.button(QMessageBox.StandardButton.Yes).setText("Permitir uma vez")
        box.button(QMessageBox.StandardButton.No).setText("Recusar")
        box.setDefaultButton(QMessageBox.StandardButton.No)
        return box.exec()==QMessageBox.StandardButton.Yes

    def tick(self):
        for _ in range(150):
            try:
                event=self.queue.get_nowait()
            except Empty:
                break
            self.handle(event)
        if time.monotonic()>=self.next_check:
            self.next_check=time.monotonic()+1
            server=self.session.server
            monitor=server.monitor
            pressure=monitor.state if monitor else "ok"
            if pressure!="ok" and not self.busy and server.proc:
                server.close()
                self.state("Em repouso para liberar memória")
            elif pressure=="critical" and self.busy and not self.cancel.is_set():
                self.cancel.set()
                self.state("Interrompendo por pressão de memória")
            if self.session.server.proc and not self.cancel.is_set() and system_info()["ram_livre_GiB"]<1.5:
                self.stop()
                if not self.busy:
                    self.session.server.close()
                self.line("Pouca RAM disponível. O JARVIS interrompeu o trabalho.",CORAL)
        if not self.busy and not self.listening:
            if self.closing:
                self.close()
                return
            if not self.paused and self.pending:
                self.next_task()
            if self.session.server.proc and time.monotonic()-self.session.last>self.session.server.idle:
                self.session.server.close()
                self.state("Em repouso")
        if self.voice.proc and self.voice.proc.poll() is not None:
            if self.voice.proc.returncode:
                self.state("Voz indisponível")
            self.voice.stop()
            self.audio.setText("Ler em voz alta")

    def bot_line(self):
        self.line("Jarvis   ",MINT,True)

    def handle(self,e):
        kind=e["event"]
        if kind=="context_revoked":
            self.output.clear()
            self.last_answer=self.current=""
            self.had_delta=False
            self.voice.stop()
            self.share=None
            self.pending.clear()
            return
        if kind=="warm":
            self.busy=False
            if self.cancel.is_set():
                self.session.server.close()
            self.state("Pausado" if self.paused else "Pronto")
            self.line(e["text"])
        elif kind=="loading":
            self.state("Carregando o modelo local…")
        elif kind=="inference_start":
            self.state("Pensando…")
        elif kind=="tool_start":
            self.tool_name=LABELS.get(e["tool"],e["tool"])
            self.state(self.tool_name)
        elif kind=="tool_end":
            if not e["ok"]: self.state("Conferindo o resultado…")
        elif kind=="observation":
            evidence=e["result"].get("evidence")
            if isinstance(evidence,dict) and evidence.get("verified"):
                self.line(f'{evidence["name"]}   {evidence["before"]} → {evidence["after"]}')
            if isinstance(evidence,list) and evidence and isinstance(evidence[0],dict) and "fonte" in evidence[0]:
                self.line(f'{evidence[0]["fonte"]}  ·  linha {evidence[0]["linha"]}')
        elif kind=="approval":
            self.state("Aguardando permissão")
            e["answer"].append(not self.cancel.is_set() and self.ask(e["prompt"]))
            e["done"].set()
        elif kind=="delta" and not self.cancel.is_set():
            if not self.had_delta:
                self.had_delta=True
                self.bot_line()
                self.reply_pos=self.output.textCursor().position()
                self.state("Respondendo")
            self.append(e["text"])
        elif kind=="result":
            self.busy=False
            self.clock.setInterval(120)
            ok=e["status"]=="answered"
            if not ok or not self.had_delta:
                self.line(e["answer"],"#edf3fc" if ok else CORAL)
            self.last_answer=e["answer"] if ok else ""
            if ok and self.had_delta and "**" in self.last_answer:
                cur=self.output.textCursor()
                cur.setPosition(self.reply_pos)
                cur.movePosition(QTextCursor.MoveOperation.End,QTextCursor.MoveMode.KeepAnchor)
                if cur.selectedText().replace("\u2029","\n")==self.last_answer:
                    cur.removeSelectedText()
                    for index,part in enumerate(self.last_answer.split("**")):
                        self.append(part,bold=bool(index%2))
            self.append("\n")
            if self.paused or self.closing:
                self.session.server.close()
            self.state("Pausado" if self.paused else "Pronto" if ok else "Interrompido")
            if ok and (self.speak or self.conversation) and not self.pending and not self.closing and not self.paused:
                self.read()
        elif kind=="transcript":
            self.listening=False
            if not self.cancel.is_set() and e.get("text"):
                self.entry.setText(e["text"])
                self.entry.setFocus()
                if self.conversation: self.submit()
                else: self.state("Revise e pressione Enter")
            else:
                self.conversation=False
                self.state("Ditado cancelado" if self.cancel.is_set() else "Não entendi o áudio")
            if e.get("error"):
                self.line(e["error"],CORAL)

    def listen(self):
        if self.listening:
            self.micstop.set()
            self.state("Transcrevendo…")
            return
        if self.busy or self.paused:
            return
        self.expand()
        if self.entry.text() and not self.ask("Substituir o texto atual pelo ditado?"):
            return
        self.voice.stop()
        self.listening=True
        self.micstop=Event()
        self.cancel=Event()
        self.state("Preparando microfone…" if self.conversation else "Ouvindo • clique no microfone para terminar")
        def work():
            try:
                if self.conversation:
                    from .listen import Recognizer
                    if not self.recognizer: self.recognizer=Recognizer()
                    def capture(feed):
                        if not self.cancel.is_set():
                            self.queue.put({"event":"mic_open"})
                            record(self.micstop,seconds=12,automatic=True,feed=feed)
                    text=self.recognizer.stream(capture,lambda part:self.queue.put({"event":"partial","text":part}),cancel=self.cancel)
                else:
                    pcm=record(self.micstop)
                    text=recognize(pcm,cancel=self.cancel) if pcm and not self.cancel.is_set() else ""
                self.queue.put({"event":"transcript","text":text})
            except Exception as exc:
                self.queue.put({"event":"transcript","error":str(exc)})
        Thread(target=work,daemon=True).start()

    def read(self):
        if self.voice.proc:
            self.voice.stop()
            self.audio.setText("Ler em voz alta")
        elif self.last_answer and not self.listening:
            try: self.voice.speak(self.last_answer)
            except (RuntimeError,OSError):
                self.conversation=False
                self.state("Voz pt-BR indisponível")
                return
            self.audio.setText("Silenciar")

    def stop(self):
        self.conversation=False
        self.pending.clear()
        self.cancel.set()
        self.micstop.set()
        self.voice.stop()
        self.audio.setText("Ler em voz alta")
        self.share=None
        self.share_btn.setText("＋")
        self.state("Parando…" if self.busy or self.listening else "Pausado" if self.paused else "Pronto")

    def pause(self):
        if self.listening:
            return
        self.conversation=False
        self.paused=not self.paused
        self.pause_btn.setText("Retomar" if self.paused else "Pausar")
        if self.paused:
            self.cancel.set()
            self.voice.stop()
            if self.busy:
                self.entry.setText(self.current)
            else:
                self.session.server.close()
            self.state("Pausado • revise o pedido antes de reenviar")
        else:
            self.state("Pronto")
            self.entry.setFocus()

    def clear(self):
        if self.busy or self.listening:
            self.state("Pare a tarefa antes de limpar")
            return
        self.stop()
        self.output.clear()
        self.entry.clear()
        self.last_answer=""
        self.session.close()

    def sharing(self):
        if self.share:
            self.share=None
            self.share_btn.setText("＋")
            self.state("Compartilhamento removido")
            return
        choices=windows()
        if not choices:
            self.expand()
            self.state("Nenhuma janela disponível")
            return
        labels=[f"{i+1}   {x.title[:95]}" for i,x in enumerate(choices)]
        name,ok=QInputDialog.getItem(self,"Compartilhar uma vez","Escolha a janela",labels,0,False)
        if not ok:
            return
        win=choices[labels.index(name)]
        kinds=["Controles e texto acessível • confirmar alterações","Uma imagem • somente leitura",
               "Imagem e controles • confirmar alterações"]
        kind,ok=QInputDialog.getItem(self,"Acesso por um pedido","O que o JARVIS pode usar?",kinds,0,False)
        if not ok:
            return
        png=None
        combined=kind==kinds[2]
        self.expand()
        try:
            if kind!=kinds[0]:
                png=win.png()
                pix=QPixmap()
                pix.loadFromData(png)
                preview=QMessageBox(self)
                preview.setWindowTitle("Imagem e controles" if combined else "Compartilhar só esta imagem?")
                preview.setIconPixmap(pix.scaled(540,330,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
                preview.setText("Confira se há dados privados. A imagem será usada apenas no próximo pedido local.")
                preview.setStandardButtons(QMessageBox.StandardButton.Ok|QMessageBox.StandardButton.Cancel)
                preview.setDefaultButton(QMessageBox.StandardButton.Cancel)
                if preview.exec()!=QMessageBox.StandardButton.Ok:
                    return
            self.share=(win,png,combined)
            self.share_btn.setText("−")
            self.state(("Imagem e controles" if combined else "Imagem" if png else "Controles")+"   ·   "+win.title[:34])
            self.entry.setFocus()
        except Exception as exc:
            self.line(str(exc),CORAL)

    def menu(self):
        menu=QMenu(self)
        if self.isWindow() and not self.windowFlags() & Qt.WindowType.FramelessWindowHint:
            menu.addAction("Minimizar",self.showMinimized)
        else:
            menu.addAction("Recolher" if self.panel.isVisible() else "Abrir conversa",lambda:self.expand(not self.panel.isVisible()))
        menu.addAction("Reativar assistente",self.warm).setEnabled(not self.busy and not self.paused and not self.listening)
        if hasattr(self,"toggle_sight"):
            menu.addAction(("✓  " if self.session.perception else "")+"Leitura da janela sob demanda",self.toggle_sight).setEnabled(not self.busy and not self.listening)
        menu.addAction("Retomar" if self.paused else "Pausar",self.pause).setEnabled(not self.listening)
        menu.addAction("Nova conversa",self.clear)
        menu.addSeparator()
        menu.addAction(("✓  " if self.speak else "")+"Falar respostas",self.toggle_voice)
        menu.addSeparator()
        if self.windowFlags() & Qt.WindowType.FramelessWindowHint:
            menu.addAction("Centralizar barra",self.position)
        menu.addAction("Sair",self.close)
        corner=self.opts.rect().bottomRight()
        corner.setX(corner.x()-menu.sizeHint().width())
        menu.exec(self.opts.mapToGlobal(corner))

    def toggle_voice(self):
        self.speak=not self.speak
        if not self.speak:
            self.voice.stop()
            self.audio.setText("Ler em voz alta")

    def memory(self):
        if self.busy or self.listening:
            self.state("Aguarde a tarefa atual")
            return
        dialog=QDialog(self)
        dialog.setWindowTitle("Memória local")
        dialog.resize(770,430)
        layout=QVBoxLayout(dialog)
        layout.addWidget(QLabel("Preferências da conversa e memórias salvas neste PC"))
        entries=QListWidget()
        entries.setWordWrap(True)
        layout.addWidget(entries)
        actions=QHBoxLayout()
        layout.addLayout(actions)
        with storage() as mem:
            rows=[]
            def refresh():
                rows[:]=[{"kind":"temporary","text":f"{k} = {v}","axis":k,"active":True}
                         for k,v in self.session.provisional.items()]+mem.export()
                entries.clear()
                for row in rows:
                    prefix={"temporary":"[só nesta conversa] ","style":"[estilo salvo] "}.get(row["kind"],"")
                    entries.addItem((prefix if row["active"] else "[anterior] ")+row["text"])
            def edit(action):
                index=entries.currentRow()
                if action!="new" and index<0:
                    return
                old=None if action=="new" else rows[index]
                if old and old["kind"]=="temporary":
                    axis=old["axis"]
                    if action=="pin":
                        if not self.ask("Usar nas próximas conversas?\n"+old["text"]): return
                        mem.save_style(axis,self.session.provisional[axis])
                    elif action!="delete": return
                    self.session.provisional.pop(axis)
                elif action=="pin": return
                elif action=="delete":
                    if not self.ask("Apagar o registro selecionado?"):
                        return
                    mem.forget(old["id"])
                elif old and old["kind"]=="style" and old["active"]:
                    from .memory import STYLE,style_pair
                    axis,previous=style_pair(old["text"])
                    choices=list(STYLE[axis])
                    value,ok=QInputDialog.getItem(dialog,"Estilo salvo",axis,choices,choices.index(previous),False)
                    if not ok: return
                    mem.save_style(axis,value)
                else:
                    if old and not old["active"]:
                        return
                    value,ok=QInputDialog.getMultiLineText(dialog,"Memória","Evite dados sensíveis • até 2.000 caracteres",
                                                           old["text"] if old else "")
                    if not ok or not 0<len(value.strip())<=2000:
                        return
                    mem.remember(old["kind"] if old else "personal",value.strip(),old["id"] if old else None)
                self.session.history.clear()
                refresh()
            refresh()
            for label,action in (("Adicionar","new"),("Corrigir","edit"),("Salvar estilo temporário","pin"),("Excluir","delete")):
                actions.addWidget(button(label,lambda a=action:edit(a)))
            def reconcile():
                from .review import review_memories
                review_memories(self,mem)
                refresh()
            def routines():
                from .review import review_routines
                review_routines(self,mem)
            actions.addWidget(button("Revisar pares",reconcile))
            actions.addWidget(button("Rotinas",routines))
            actions.addStretch()
            actions.addWidget(button("Fechar",dialog.accept))
            dialog.exec()

    def closeEvent(self,e):
        self.closing=True
        self.stop()
        if self.busy or self.listening:
            e.ignore()
            return
        self.clock.stop()
        if self.recognizer: self.recognizer.close()
        self.session.close()
        e.accept()

    def run(self):
        self.show()
        self.entry.setFocus()
        self.app.exec()
