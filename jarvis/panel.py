"""Única ação de desktop. Abre e observa só o painel deste programa."""
import ctypes
from ctypes import wintypes as w
import subprocess
import sys
import time
import atexit

TITLE = "JARVIS | Painel local"
_child = None


def visible(pid):
    user = ctypes.WinDLL("user32")
    found = []
    @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def callback(hwnd, param):
        owner = w.DWORD()
        handle = w.HWND(hwnd)
        user.GetWindowThreadProcessId(handle, ctypes.byref(owner))
        if owner.value == pid and user.IsWindowVisible(handle):
            text = ctypes.create_unicode_buffer(100)
            user.GetWindowTextW(handle, text, len(text))
            if text.value == TITLE:
                found.append(hwnd)
        return True
    user.EnumWindows(callback, 0)
    return bool(found)


@atexit.register
def shutdown():
    global _child
    if _child is not None and _child.poll() is None:
        _child.terminate()
        _child.wait(timeout=3)
    _child = None


def launch(app):
    global _child
    if app != "painel":
        raise PermissionError()
    if _child is None or _child.poll() is not None:
        _child = subprocess.Popen([sys.executable, "-I", __file__],
                                  creationflags=subprocess.CREATE_NO_WINDOW)
    for _ in range(60):
        if _child.poll() is not None:
            break
        if visible(_child.pid):
            return {"app":app, "titulo":TITLE, "visivel":True}
        time.sleep(.05)
    shutdown()
    raise TimeoutError("Janela não confirmada")


if __name__ == "__main__":
    import tkinter as tk
    from datetime import datetime
    root = tk.Tk()
    root.title(TITLE)
    root.configure(bg="#102332")
    root.geometry("360x185")
    tk.Label(root, text="J A R V I S     /     LOCAL", fg="#68e6c2", bg="#102332",
             font=("Segoe UI",10,"bold")).pack(pady=(26,4))
    clock = tk.Label(root, bg="#102332", fg="white", font=("Consolas",30))
    clock.pack()
    def tick():
        clock.config(text=datetime.now().strftime("%H:%M:%S"))
        root.after(500,tick)
    tick()
    tk.Button(root, text="Fechar painel", command=root.destroy, relief="flat",
              bg="#29445a", fg="white", padx=15, pady=4).pack(pady=10)
    root.after(600000, root.destroy)
    root.mainloop()
