"""Janela fictícia isolada para testar acessibilidade. Nunca acessa apps do usuário."""
import sys
from PySide6.QtWidgets import QApplication,QCheckBox,QWidget,QVBoxLayout,QLabel
from PySide6.QtCore import QTimer

app=QApplication([])
win=QWidget()
win.setWindowTitle("Oficina local • demonstração")
layout=QVBoxLayout(win)
layout.addWidget(QLabel("Preferências da maquete"))
names=["Exibir grade","Mostrar legendas","Sincronizar relógio"]
if "reverse" in sys.argv:
    names.reverse()
for name in names:
    box=QCheckBox(name)
    box.setChecked(name=="Exibir grade")
    layout.addWidget(box)
win.resize(380,210)
win.show()
QTimer.singleShot(120000,app.quit)
app.exec()
