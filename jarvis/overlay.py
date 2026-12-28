"""Janela compacta flutuante ligada à mesma sessão do chat principal."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QWidget, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton


class MiniOverlay(QWidget):
    """Superfície compacta; não cria outro agente nem outra sessão."""

    def __init__(self, owner):
        flags = (Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint |
                 Qt.WindowType.WindowStaysOnTopHint)
        super().__init__(None, flags)
        self.owner = owner
        self.setWindowTitle("JARVIS • Mini")
        self.setFixedSize(510, 66)
        self.setStyleSheet("""
            QWidget { font-family: 'Segoe UI'; color: #f1f5fd; font-size: 13px; }
            QFrame#surface { background: #141a25; border: 1px solid #46546a; border-radius: 24px; }
            QLabel#brand { color: #83edd0; font-weight: 700; letter-spacing: 1px; }
            QLabel#state { color: #aab8ce; font-size: 11px; }
            QLineEdit { background: #0e141f; border: 1px solid #354051; border-radius: 16px;
                        padding: 8px 12px; selection-background-color: #285d65; }
            QPushButton { background: #202a39; border: 0; border-radius: 16px; padding: 7px 11px; }
            QPushButton:hover { background: #303e54; }
            QPushButton#accent { background: #83edd0; color: #132422; font-weight: 700; }
            QPushButton#stop { background: #ff9e93; color: #321818; font-weight: 700; }
        """)
        root = QHBoxLayout(self)
        root.setContentsMargins(3, 3, 3, 3)
        surface = QFrame(objectName="surface")
        row = QHBoxLayout(surface)
        row.setContentsMargins(13, 7, 10, 7)
        row.setSpacing(7)
        brand = QLabel("JARVIS", objectName="brand")
        row.addWidget(brand)
        self.state = QLabel("Pronto", objectName="state")
        self.state.setMinimumWidth(58)
        self.state.setMaximumWidth(104)
        row.addWidget(self.state)
        self.vision = QPushButton("Vis\u00e3o")
        self.vision.setObjectName("stop")
        self.vision.setAccessibleName("Parar captura da janela")
        self.vision.clicked.connect(self.stop_vision)
        self.vision.hide()
        row.addWidget(self.vision)
        self.entry = QLineEdit()
        self.entry.setPlaceholderText("Fale ou escreva…")
        self.entry.setMaxLength(4000)
        self.entry.returnPressed.connect(self.send)
        row.addWidget(self.entry, 1)
        self.mic = QPushButton("🎙")
        self.mic.setToolTip("Iniciar ou parar conversa contínua")
        self.mic.clicked.connect(lambda: self.owner.toggle_conversation())
        row.addWidget(self.mic)
        self.submit_button = QPushButton("↑")
        self.submit_button.setObjectName("accent")
        self.submit_button.setToolTip("Enviar pedido")
        self.submit_button.clicked.connect(self.send)
        row.addWidget(self.submit_button)
        expand = QPushButton("↗")
        expand.setToolTip("Abrir conversa completa")
        expand.clicked.connect(self.owner.show_full)
        row.addWidget(expand)
        close = QPushButton("×")
        close.setToolTip("Fechar JARVIS")
        close.clicked.connect(self.owner.close)
        row.addWidget(close)
        root.addWidget(surface)
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.refresh)
        self.refresh_timer.start(200)

    def send(self):
        text = self.entry.text().strip()
        if not text:
            return
        self.owner.entry.setText(text)
        self.entry.clear()
        self.owner.submit()
        self.refresh()

    def stop_vision(self):
        self.owner.stop_live_preview()
        self.refresh()

    def refresh(self):
        self.state.setText(self.owner.status.text()[:28])
        self.vision.setVisible(bool(self.owner.preview_active))
        if self.owner.preview_active and self.owner.preview_target:
            self.vision.setToolTip("Captura local ativa: "+self.owner.preview_target.title[:80]+". Clique para parar.")
        active = bool(self.owner.conversation)
        self.mic.setText("■" if active else "🎙")
        self.mic.setObjectName("stop" if active else "")
        self.mic.style().unpolish(self.mic)
        self.mic.style().polish(self.mic)
