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
from .server import checked, BUNDLE, PS, HIDDEN
from .tools import Tool, StaleTarget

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
        worker=checked(BUNDLE/"runtime"/"Access.exe")
        if worker.is_file():
            payload=json.dumps(dict(vars(self),capture=True)).encode()+b"\n"
            proc=subprocess.run([str(worker)],input=payload,capture_output=True,timeout=3,creationflags=HIDDEN)
            if proc.returncode:
                raise RuntimeError("A captura desta janela não está disponível.")
            from PIL import Image
            image=Image.open(io.BytesIO(proc.stdout)).convert("RGB")
        else:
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


def shortcuts():
    """MS-SHLLINK 2.5.4, somente blocos de destino nos acessórios comuns.
    Não executa o atalho, não segue links e nunca reaproveita seus argumentos.
    """
    import struct
    base=checked(Path("C:/ProgramData/Microsoft/Windows/Start Menu/Programs/Accessories"))
    roots={"%windir%":Path("C:/Windows"),"%systemroot%":Path("C:/Windows"),
           "%programfiles%":Path("C:/Program Files"),"%programfiles(x86)%":Path("C:/Program Files (x86)")}
    marker=struct.pack("<II",0x314,0xa0000001)
    for item in base.glob("*.lnk"):
        try:
            if checked(item).stat().st_size>65536:
                continue
            data=item.read_bytes()
            start=data.find(marker)
            if start<0 or data.count(marker)!=1 or start+0x314>len(data):
                continue
            raw=data[start+268:start+0x314].decode("utf-16-le").split("\0")[0]
            prefix,_,rest=raw.partition("\\")
            anchor=roots.get(prefix.casefold())
            if anchor is None or not rest or Path(rest).anchor or ":" in rest:
                continue
            path=checked(anchor/rest)
            if anchor.name=="Windows" and path.parent!=anchor/"System32":
                continue
            if path.suffix.lower()==".exe" and path.is_file() and path.stem.casefold()==item.stem.casefold():
                yield item.stem.casefold(),str(path)
        except (OSError,ValueError):
            continue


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
    for name,exe in shortcuts():
        apps.setdefault(name,exe)
    return apps


class Apps:
    def __init__(self,approve,cancel):
        self.approve,self.cancel=approve,cancel
        self.items={}
        self.attached=False

    def discover(self):
        self.items={}
        for win in windows():
            path=program(win.pid)
            if path.lower().startswith("c:\\"):
                self.items.setdefault(Path(path).stem.casefold(), (path,win))
        for name,path in applications().items():
            self.items.setdefault(name,(path,None))
        return [{"app":name,"aberto":bool(item[1])} for name,item in list(self.items.items())[:100]]

    def lookup(self,app):
        if not self.items:
            self.discover()
        return self.items[app.casefold()]

    def activate(self,app):
        path,win=self.lookup(app)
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
            return {"aplicativo":app,"em_foco":True,"leitura_e_edicao":"Use attach_window para observar antes de editar."}
        if applications().get(app.casefold())!=path:
            raise PermissionError()
        proc=subprocess.Popen([path],cwd=str(Path(path).parent),shell=False)
        for _ in range(32):
            if self.cancel.wait(.2):
                raise InterruptedError()
            for opened in windows(proc.pid):
                if program(opened.pid).casefold()==path.casefold():
                    self.items[app.casefold()]=(path,opened)
                    return {"aplicativo":app,"janela_visivel":True,"leitura_e_edicao":"Use attach_window para observar antes de editar."}
        raise RuntimeError("Janela não confirmada")

    def attach(self,app):
        path,win=self.lookup(app)
        if win is None or self.attached:
            raise ValueError("Primeiro encontre a janela aberta")
        win.check()
        if not self.approve(f"Ler o texto e os controles da janela para este pedido?\n{win.title}\n{path}\nAlterações exigem outra confirmação."):
            raise PermissionError()
        if self.cancel.is_set() or program(win.pid).casefold()!=path.casefold():
            raise InterruptedError()
        ui=Controls(win,self.approve,self.cancel)
        info=ui.inspect()
        ui.register(self.registry)
        self.attached=True
        return info

    def register(self,reg):
        self.registry=reg
        reg.add(Tool("attach_window","Para ler ou editar um aplicativo aberto, observe a janela. Primeiro use list_apps. Pede permissão por tarefa e disponibiliza ferramentas de controle.",
                     {"app":"Identificador exato de aplicativo aberto"},self.attach),effect=True)
        reg.add(Tool("list_apps","Descobre aplicativos abertos e instalados no Windows, sem títulos. Use antes de ativar.",{},self.discover))
        reg.add(Tool("activate_app","Ativa ou inicia um aplicativo descoberto, com confirmação do usuário.",
                     {"app":"Nome exato obtido de list_apps"},self.activate),effect=True)


class Controls:
    def __init__(self,win,approve,cancel):
        self.win,self.approve,self.cancel=win,approve,cancel
        self.snapshot={}
        self.native={}
        self.serial=0
        self.previous={}
        self.last_action=None
        self.transitions={}

    def _call(self,**extra):
        self.win.check()
        if self.cancel.is_set():
            raise InterruptedError()
        if USER.IsIconic(w.HWND(self.win.hwnd)):
            raise RuntimeError("Janela minimizada")
        worker=checked(BUNDLE/"runtime"/"Access.exe")
        if worker.is_file():
            cmd=[str(worker)]
        else:
            script=checked(BUNDLE/"scripts"/"controls.ps1").read_text(encoding="utf8")
            cmd=[PS,"-NoProfile","-NonInteractive","-Command",script]
        if "target" in extra:
            target=extra["target"]
            extra["target"]=dict(target,id=self.native[target["id"]])
        body=json.dumps(dict(vars(self.win),**extra)).encode("ascii")+b"\n"
        proc=subprocess.run(cmd,input=body,
                            stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=HIDDEN,timeout=7)
        if proc.returncode==3 and worker.is_file() and "target" in extra:
            self.win.check()
            self.snapshot={}
            raise StaleTarget()
        if proc.returncode:
            raise RuntimeError("Controle indisponível ou alterado")
        response=json.loads(proc.stdout)
        if extra.get("desired")=="append" and response.get("verified"):
            current=identify(self.win.hwnd)
            if current.pid!=self.win.pid:
                raise RuntimeError("Alvo mudou")
            self.win=current
        else:
            self.win.check()
        return response

    def inspect(self):
        self.snapshot={}
        data=self._call()
        # IDs de apresentação nunca são reciclados nesta conexão. O worker recebe o ID original.
        self.native={}
        current={}
        public=[]
        for x in data["controls"]:
            self.serial+=1
            key=str(self.serial)
            self.native[key]=x["id"]
            self.snapshot[key]=dict(x,id=key)
            public.append(self.snapshot[key])
            identity=(x.get("runtime"),x["type"],x["name"],x.get("action"))
            current[identity]=(key,x.get("state"))
        change={}
        if self.previous:
            change={"novos":[current[k][0] for k in current if k not in self.previous],
                    "removidos":sum(k not in current for k in self.previous),
                    "alterados":[v[0] for k,v in current.items() if k in self.previous and self.previous[k][1]!=v[1]]}
            if self.last_action:
                action,expected=self.last_action
                self.last_action=None
                identity=action[1:5]
                if identity in current and identity[3] in ("toggle","select") and current[identity][1]!=expected:
                    self.snapshot={}
                    raise RuntimeError("O controle mudou novamente após a confirmação")
                added=tuple(k for k in current if k not in self.previous and k[1] in
                            ("Button","TabItem","CheckBox","RadioButton","ComboBox","MenuItem"))
                if added:
                    self.transitions[action]=added[:8]
                    if len(self.transitions)>32: self.transitions.pop(next(iter(self.transitions)))
        self.previous=current
        self.last_action=None
        useful=[x for x in public if x["type"] not in ("TitleBar","Window","MenuBar")]
        useful.sort(key=lambda x:0 if x.get("action") or x["type"] in ("Edit","Document") else 1)
        # Não truncar botões no fim da árvore. Os IDs são válidos só nesta janela.
        rows=[{k:v for k,v in x.items() if k!="runtime" and v} for x in useful]
        for row in rows:
            raw=self.snapshot[row["id"]]
            revealed=self.transitions.get(self.key(raw))
            if revealed:
                row["revelou"]=[x[2][:48] for x in revealed if x not in current and x[2]][:4]
        return {"janela":self.win.title,"limite":data["limited"],"controles":rows,"mudancas":change}

    def key(self,row):
        return (self.win,row.get("runtime"),row["type"],row.get("name"),row.get("action"),row.get("state"))

    def locate(self,id):
        result=self._call(target=self.snapshot[id],desired="locate")
        return {"id":id,"nome":result["name"],"tipo":result["type"],
                "x_percentual":result["px"],"y_percentual":result["py"],"origem":"canto superior esquerdo da janela"}

    def change(self,id,desired):
        target=self.snapshot[id]
        allowed={"toggle":("On","Off"),"select":("True",),"scroll":("up","down")}
        if desired not in allowed.get(target["action"],()):
            raise ValueError("Ação incompatível")
        self.snapshot={}
        if target["state"]==desired:
            self._call(target=target,desired="locate")
            return {"estado_anterior":desired,"alterado":False}
        if not self.approve(f'{self.win.title}\n{target["type"]} · {target["name"]}\n{target["state"]} → {desired}'):
            raise PermissionError()
        result=self._call(target=target,desired=desired)
        if result.get("verified"):
            self.last_action=(self.key(target),desired)
        return result

    def append(self,id,text):
        target=self.snapshot[id]
        if target["action"]!="append" or not text.strip() or len(text)>800 or any(ord(ch)<32 and ch not in "\n\r\t" for ch in text):
            raise ValueError("Texto ou campo inválido")
        self.snapshot={}
        if not self.approve(f'Acrescentar texto ao final do campo {id} • {target["name"]}\n{self.win.title}\n\n{text}'):
            raise PermissionError()
        return self._call(target=target,desired="append",text=text)

    def point(self,id):
        from .pointer import point_at
        target=self.snapshot[id]
        if not self.approve(f'Mover o ponteiro até este controle sem clicar? A passagem do mouse pode abrir menus.\n{self.win.title}\n{target["type"]} · {target["name"]}'):
            raise PermissionError()
        result=self._call(target=target,desired="locate")
        point_at(self.win,result["screenX"],result["screenY"],self.cancel)
        return {"nome":result["name"],"ponteiro_confirmado":True,"clique":False}

    def available(self,name):
        if not self.snapshot: return True
        actions={row.get("action") for row in self.snapshot.values()}
        if name=="append_text": return "append" in actions
        if name=="change_control": return bool(actions.intersection(("toggle","select","scroll")))
        return True

    def register(self,reg):
        reg.private=True
        self.transitions=getattr(reg,"navigation",self.transitions)
        reg.available=self.available
        reg.observe="inspect_window"
        reg.add(Tool("inspect_window","Atualiza a observação da janela caso necessário. O estado inicial já foi lido.",{},self.inspect))
        reg.add(Tool("locate_control","Localiza e confirma a posição de um controle observado, sem clicar nem mover o cursor. Use para indicar onde fica uma opção.",
                     {"id":"ID textual do controle observado"},self.locate))
        reg.add(Tool("point_control","Somente se pedirem mover fisicamente o mouse. Requer permissão. Não clica.",
                     {"id":"ID textual do controle visível"},self.point),effect=True)
        reg.add(Tool("change_control","Muda um controle observado após autorização e verifica o resultado. Não repita se falhar.",
                     {"id":"ID textual retornado por inspect_window","desired":"toggle: On ou Off. select: True. scroll: up ou down."},self.change),effect=True)

        reg.add(Tool("append_text","Acrescenta uma linha ao final de um campo com action append. Copie literalmente o texto solicitado sem incluir delimitadores de citação nem adicionar explicações, pontuação ou quebras extras. Não envia nem salva.",
                     {"id":"ID textual do campo editável","text":"Conteúdo a acrescentar, sem aspas extras"},self.append),effect=True)
