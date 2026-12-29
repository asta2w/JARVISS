"""Janela fictícia isolada para testar acessibilidade. Nunca acessa apps do usuário."""
import sys
from PySide6.QtWidgets import QApplication,QCheckBox,QWidget,QVBoxLayout,QLabel
from PySide6.QtCore import QTimer

app=QApplication([])
win=QWidget()
win.setWindowTitle("Oficina local • demonstração")
layout=QVBoxLayout(win)
if "other_title" in sys.argv:
    win.setWindowTitle("Oficina local • arquivo")
    layout.addWidget(QLabel("Inventário de peças"))
else:
    layout.addWidget(QLabel("Preferências da maquete"))
names=["Exibir grade","Mostrar legendas","Sincronizar relógio"]
if "reverse" in sys.argv:
    names.reverse()
    from PySide6.QtCore import Qt
    win.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
if "dynamic" in sys.argv:
    from pathlib import Path
    from PySide6.QtCore import Qt
    win.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
    win.setWindowFlag(Qt.WindowType.WindowDoesNotAcceptFocus)
    win.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    directory=Path(sys.argv[-1])
    names=["Painel avançado","Manter originais","Ordenar pastas"]
    child=QCheckBox("Detalhar previsão")
    child.hide()
    def mutate():
        if (directory/"change").is_file():
            timer.stop()
            old=layout.itemAt(1).widget()
            old.hide()
            old.deleteLater()
            layout.insertWidget(1,QCheckBox("Modo compacto"))
            replacement=QCheckBox("Painel avançado")
            replacement.toggled.connect(child.setVisible)
            def record(value):
                with (directory/"observed").open("a") as f: print(int(value),file=f)
            replacement.toggled.connect(record)
            layout.addWidget(replacement)
            (directory/"ready").touch()
    timer=QTimer()
    timer.timeout.connect(mutate)
    timer.start(40)
if "perception_variant" in sys.argv:
    names=["Exibir guias","Manter proporcao","Mostrar contorno"]
for name in names:
    box=QCheckBox(name)
    box.setChecked(name in ("Exibir grade","Manter proporcao"))
    layout.addWidget(box)
    if name=="Painel avançado": box.toggled.connect(child.setVisible)
if "dynamic" in sys.argv: layout.addWidget(child)
win.resize(510,260) if "other_title" in sys.argv else win.resize(380,210)
win.show()
QTimer.singleShot(120000,app.quit)
app.exec()
