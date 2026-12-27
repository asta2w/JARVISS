"""Elementos gráficos vetoriais locais do chat."""
import math
from PySide6.QtCore import Qt, QSize, QRectF
from PySide6.QtGui import (QColor, QPainter, QPainterPath, QPen, QPixmap, QIcon,
                           QLinearGradient, QRadialGradient, QBrush)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QWidget
from .desktop import button


PATHS={
    "new":"M12 5H6a3 3 0 0 0-3 3v10a3 3 0 0 0 3 3h10a3 3 0 0 0 3-3v-6 M10 14l1-4 8-8 3 3-8 8z",
    "activity":"M2 12h5l3-8 4 16 3-8h5",
    "settings":"M3 7h3m4 0h11M3 17h11m4 0h3 M10.5 7a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0 M18.5 17a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0",
    "screen":"M4 4h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2 M12 18v3m-4 0h8",
    "folder":"M3 8V6a2 2 0 0 1 2-2h5l3 3h6a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8z M3 10h18",
    "apps":"M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z",
    "memory":"M9 5a3 3 0 0 0-5 3 5 5 0 0 0 0 8 4.5 4.5 0 0 0 8 3V5a3 3 0 0 0-3-2M15 5a3 3 0 0 1 5 3 5 5 0 0 1 0 8 4.5 4.5 0 0 1-8 3V5a3 3 0 0 1 3-2M8 12a4 4 0 0 1 4 4m4-7a4 4 0 0 0-4 4",
    "mic":"M9 6a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0zM5 11v1a7 7 0 0 0 14 0v-1m-7 8v3",
    "send":"M12 20V4m-7 7 7-7 7 7",
    "stop":"M6 6h12v12H6z",
    "plus":"M5 12h14M12 5v14",
    "close":"M6 6l12 12M6 18 18 6",
}


def icon(name,color="#c6cbd8"):
    data=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{PATHS[name]}" fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    pm=QPixmap(64,64)
    pm.fill(Qt.GlobalColor.transparent)
    painter=QPainter(pm)
    QSvgRenderer(data.encode()).render(painter)
    painter.end()
    return QIcon(pm)


def action(name,slot,tip,text="",kind="icon",color="#c6cbd8",size=19):
    b=button(text,slot,tip,kind)
    b.setIcon(icon(name,color))
    b.setIconSize(QSize(size,size))
    return b


def emblem():
    pm=QPixmap(128,128)
    pm.fill(Qt.GlobalColor.transparent)
    p=QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.translate(64,64)
    p.rotate(26)
    for i in range(3):
        grad=QLinearGradient(-50,-34,50,35)
        for pos,val in [(0,"#86fbed"),(.54,"#789bff"),(1,"#c09aff")]:
            grad.setColorAt(pos,QColor(val))
        p.setPen(QPen(QBrush(grad),9))
        p.drawRoundedRect(QRectF(-51,-26,102,52),26,26)
        p.rotate(60)
    p.end()
    return pm


class Wave(QWidget):
    """Forma estática em cache para não ocupar a GPU durante a inferência."""
    def __init__(self):
        super().__init__()
        self.setMaximumHeight(178)
        self.setMinimumHeight(85)
        self.cache=None

    def paintEvent(self,event):
        ratio=self.devicePixelRatioF()
        if self.cache is None or self.cache.devicePixelRatio()!=ratio:
            pm=QPixmap(round(680*ratio),round(200*ratio))
            pm.setDevicePixelRatio(ratio)
            pm.fill(Qt.GlobalColor.transparent)
            p=QPainter(pm)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.translate(340,102)
            for x,y,hue in ((-90,-2,"#3fdbff"),(4,0,"#4164ff"),(95,2,"#975af9")):
                p.save()
                p.translate(x,y)
                p.scale(1,.54)
                halo=QRadialGradient(0,0,178)
                for at,opacity in ((0,53),(.56,18),(1,0)):
                    c=QColor(hue)
                    c.setAlpha(opacity)
                    halo.setColorAt(at,c)
                p.fillRect(QRectF(-180,-180,360,360),halo)
                p.restore()
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
            for band in range(2):
                for j in range(36):
                    f=j/35
                    path=QPainterPath()
                    for n in range(321):
                        x=n*2-320
                        u=x/320
                        env=math.exp(-6*u*u)*(1-u*u)
                        phase=4.15*math.pi*u + 2.25*f + band*2.35
                        offset=22*(f-.5)+12*math.sin(5*u+f*4)
                        y=env*((64-24*band)*math.sin(phase)+offset+8*math.sin(4*f-8*u))
                        (path.lineTo if n else path.moveTo)(x,y)
                    gradient=QLinearGradient(-316,0,316,0)
                    for pos,color,alpha in ((0,"#19afcd",0),(.26,"#21eadb",1),(.49,"#448aff",1),
                                             (.7,"#975eff",1),(.85,"#e881fc",.65),(1,"#bf6cff",0)):
                        c=QColor(color)
                        c.setAlpha(round(alpha*(124 if j in (0,35) else 36+24*math.cos(6*f))))
                        gradient.setColorAt(pos,c)
                    p.setPen(QPen(QBrush(gradient),1.25 if j in (0,35) else .78))
                    p.drawPath(path)
            p.end()
            self.cache=pm
        painter=QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        scale=min(1,self.width()/680,self.height()/200)
        painter.translate(self.width()/2,self.height()/2)
        painter.scale(scale,scale)
        painter.drawPixmap(-340,-100,self.cache)
        painter.end()
