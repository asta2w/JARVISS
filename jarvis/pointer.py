"""Ponteiro opcional. O modelo não fornece coordenadas, comandos de teclado ou cliques."""
import ctypes as c
from ctypes import wintypes as w
import os
import sys
from .server import checked, BUNDLE
from .windows import USER

USER.WindowFromPoint.argtypes=[w.POINT]
USER.WindowFromPoint.restype=w.HWND
USER.GetAncestor.argtypes=[w.HWND,w.UINT]
USER.GetAncestor.restype=w.HWND


def backend():
    if not getattr(sys,"frozen",False):
        directory=checked(BUNDLE/"runtime"/"automation")
        if not checked(directory/"pyautogui"/"__init__.py").is_file():
            raise RuntimeError("PyAutoGUI local indisponível")
        if str(directory) not in sys.path:
            sys.path.insert(0,str(directory))
    import pyautogui
    if not pyautogui.FAILSAFE:
        raise RuntimeError("Proteção do mouse desativada")
    return pyautogui


def visible(win,x,y):
    win.check()
    foreground=USER.GetForegroundWindow()
    pid=w.DWORD()
    USER.GetWindowThreadProcessId(w.HWND(foreground),c.byref(pid))
    return (foreground==win.hwnd or pid.value==os.getpid()) and (
        USER.GetAncestor(USER.WindowFromPoint(w.POINT(x,y)),2)==win.hwnd
        and not USER.IsIconic(w.HWND(win.hwnd))
        and not any(USER.GetAsyncKeyState(k)&0x8000 for k in (1,2,4,5,6,27)))


def point_at(win,x,y,cancel):
    if cancel.is_set(): raise InterruptedError()
    mouse=backend()
    if not mouse.onScreen(x,y) or (x,y) in map(tuple,mouse.FAILSAFE_POINTS):
        raise ValueError("Fora do monitor principal ou em canto de emergência")
    original=mouse.position()
    mouse.failSafeCheck()
    if cancel.wait(.08) or not visible(win,x,y) or mouse.position()!=original or cancel.is_set():
        raise InterruptedError()
    mouse.moveTo(x,y)
    if mouse.position()!=(x,y) or not visible(win,x,y):
        raise RuntimeError("Ponteiro não confirmado")
