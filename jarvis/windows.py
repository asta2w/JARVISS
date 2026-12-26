"""Integração genérica com janelas e controles acessíveis. Nenhuma coordenada fixa."""
import base64
import ctypes as c
from ctypes import wintypes as w
from dataclasses import dataclass
import io
import json
import os
from pathlib import Path
import subprocess
import time
import winreg
from .server import checked, ROOT, PS, HIDDEN
from .tools import Tool

USER = c.WinDLL("user32")
KERNEL = c.WinDLL("kernel32")
KERNEL.OpenProcess.restype = w.HANDLE
USER.GetForegroundWindow.restype = w.HWND


def program(pid):
    handle = w.HANDLE(KERNEL.OpenProcess(0x1000,False,pid))
    if not handle:
        return ""
    try:
        buf = c.create_unicode_buffer(4096)
        size = w.DWORD(len(buf))
        if KERNEL.QueryFullProcessImageNameW(handle,0,buf,c.byref(size)):
            return buf.value
        return ""
    finally:
        KERNEL.CloseHandle(handle)


@dataclass(frozen=True)
class Window:
    hwnd: int
    pid: int
    title: str

    def check(self):
        if identify(self.hwnd) != self or not self.title.strip():
            raise RuntimeError("A janela mudou. Compartilhe novamente.")

    def png(self):
        from PIL import ImageGrab
        self.check()
        if USER.IsIconic(w.HWND(self.hwnd)):
            raise RuntimeError("Restaure a janela antes de compartilhar.")
        image = ImageGrab.grab(window=self.hwnd)
        self.check()
        image.thumbnail((1280,900))
        if len(image.getcolors(1) or []) == 1:
            raise ValueError("A janela não disponibilizou a imagem.")
        out = io.BytesIO()
        image.save(out,"PNG")
        return out.getvalue()


def identify(hwnd):
    handle = w.HWND(hwnd)
    pid = w.DWORD()
    USER.GetWindowThreadProcessId(handle,c.byref(pid))
    text = c.create_unicode_buffer(1024)
    USER.GetWindowTextW(handle,text,len(text))
    return Window(hwnd,pid.value,text.value)


def windows(pid=None):
    entries=[]
    @c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
    def visit(hwnd,_):
        h=w.HWND(hwnd)
        owner=w.DWORD()
        USER.GetWindowThreadProcessId(h,c.byref(owner))
        if owner.value==os.getpid() or (pid and owner.value!=pid) or not USER.IsWindowVisible(h):
            return True
        if not program(owner.value).lower().startswith("c:\\"):
            return True
        win=identify(hwnd)
        if win.title.strip():
            entries.append(win)
        return True
    USER.EnumWindows(visit,0)
    return entries


def applications():
    """Somente App Paths registrados em diretórios confiáveis. Sem resolução de atalhos."""
    roots=(Path("C:/Program Files"),Path("C:/Program Files (x86)"),Path.home()/"AppData/Local/Programs")
    apps={}
    for hive in (winreg.HKEY_LOCAL_MACHINE,winreg.HKEY_CURRENT_USER):
        try:
            with winreg.OpenKey(hive,r"Software\Microsoft\Windows\CurrentVersion\App Paths") as key:
                for i in range(winreg.QueryInfoKey(key)[0]):
                    try:
                        name=winreg.EnumKey(key,i)
                        raw=winreg.QueryValue(key,name).strip('"')
                        p=Path(raw)
                        if (p.name.casefold()!=name.casefold() or p.suffix.lower()!=".exe"
                            or not any(p.is_relative_to(r) for r in roots)):
                            continue
                        if checked(p).is_file():
                            apps.setdefault(p.stem.casefold(),str(p))
                    except (ValueError,OSError,AttributeError):
                        pass
        except OSError:
            continue
    # Alguns instaladores por usuário registram a pasta e versões, sem App Paths.
    local=Path.home()/"AppData/Local"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\CurrentVersion\Uninstall") as key:
            for i in range(winreg.QueryInfoKey(key)[0]):
                name=winreg.EnumKey(key,i)
                if not name.isalnum():
                    continue
                try:
                    with winreg.OpenKey(key,name) as child:
                        folder=Path(winreg.QueryValueEx(child,"InstallLocation")[0])
                    if folder!=local/name or not checked(folder).is_dir():
                        continue
                    versions=[]
                    for sub in folder.glob("app-*"):
                        version=sub.name[4:].split(".")
                        if not all(n.isdecimal() and len(n)<8 for n in version):
                            continue
                        exe=checked(sub/(name+".exe"))
                        if exe.is_file():
                            versions.append((tuple(map(int,version)),str(exe)))
                    if versions:
                        apps.setdefault(name.casefold(),max(versions)[1])
                except (TypeError,ValueError,OSError):
                    continue
    except OSError:
        pass
    return apps


class Apps:
    def __init__(self,approve,cancel):
        self.approve,self.cancel=approve,cancel
        self.items={}

    def discover(self):
        self.items={}
        for win in windows():
            path=program(win.pid)
            if path.lower().startswith("c:\\"):
                self.items.setdefault(Path(path).stem.casefold(), (path,win))
        for name,path in applications().items():
            self.items.setdefault(name,(path,None))
        return [{"app":name,"aberto":bool(item[1])} for name,item in list(self.items.items())[:100]]

    def activate(self,app):
        path,win=self.items[app.casefold()]
        detail="Trazer janela para frente\n"+win.title if win else "Iniciar aplicativo sem argumentos\n"+path
        if not self.approve(detail) or self.cancel.is_set():
            raise PermissionError()
        if win:
            win.check()
            h=w.HWND(win.hwnd)
            if USER.IsIconic(h):
                USER.ShowWindow(h,9)
            USER.SetForegroundWindow(h)
            time.sleep(.12)
            if USER.GetForegroundWindow()!=win.hwnd:
                raise RuntimeError("Foco não confirmado")
            return {"aplicativo":app,"em_foco":True}
        if applications().get(app.casefold())!=path:
            raise PermissionError()
        proc=subprocess.Popen([path],cwd=str(Path(path).parent),shell=False)
        for _ in range(32):
            if self.cancel.wait(.2):
                raise InterruptedError()
            if any(program(x.pid).casefold()==path.casefold() for x in windows(proc.pid)):
                return {"aplicativo":app,"janela_visivel":True}
        raise RuntimeError("Janela não confirmada")

    def register(self,reg):
        reg.add(Tool("list_apps","Descobre aplicativos abertos e instalados no Windows, sem títulos. Use antes de ativar.",{},self.discover))
        reg.add(Tool("activate_app","Ativa ou inicia um aplicativo descoberto, com confirmação do usuário.",
                     {"app":"Nome exato obtido de list_apps"},self.activate),effect=True)


class Controls:
    def __init__(self,win,approve,cancel):
        self.win,self.approve,self.cancel=win,approve,cancel
        self.snapshot={}

    def _call(self,**extra):
        self.win.check()
        if self.cancel.is_set():
            raise InterruptedError()
        script=checked(ROOT/"scripts"/"controls.ps1").read_text(encoding="utf8")
        body=json.dumps(dict(vars(self.win),**extra)).encode("ascii")+b"\n"
        proc=subprocess.run([PS,"-NoProfile","-NonInteractive","-Command",script],input=body,
                            stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=HIDDEN,timeout=7)
        if proc.returncode:
            raise RuntimeError("Controle indisponível ou alterado")
        self.win.check()
        return json.loads(proc.stdout)

    def inspect(self):
        self.snapshot={}
        data=self._call()
        self.snapshot={x["id"]:x for x in data["controls"]}
        return {"janela":self.win.title,"limite":data["limited"],
                "controles":[{k:v for k,v in x.items() if k!="runtime" and v} for x in data["controls"]]}

    def change(self,id,desired):
        target=self.snapshot[id]
        allowed={"toggle":("On","Off"),"select":("True",),"scroll":("up","down")}
        if desired not in allowed.get(target["action"],()):
            raise ValueError("Ação incompatível")
        self.snapshot={}
        if target["state"]==desired:
            return {"estado_anterior":desired,"alterado":False}
        if not self.approve(f'{self.win.title}\n{target["type"]} · {target["name"]}\n{target["state"]} → {desired}'):
            raise PermissionError()
        return self._call(target=target,desired=desired)

    def register(self,reg):
        reg.private=True
        reg.observe="inspect_window"
        reg.add(Tool("inspect_window","Atualiza a observação da janela caso necessário. O estado inicial já foi lido.",{},self.inspect))
        reg.add(Tool("change_control","Muda um controle observado após autorização e verifica o resultado. Não repita se falhar.",
                     {"id":"ID textual retornado por inspect_window","desired":"toggle: On ou Off. select: True. scroll: up ou down."},self.change),effect=True)
