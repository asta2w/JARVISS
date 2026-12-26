"""Janelas reais. Não salva capturas, títulos do Discord, mensagens, nomes ou o perfil de navegação."""
import base64
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
import io
import json
import subprocess
import tempfile
from threading import Event
import time
from PIL import Image, ImageStat
from jarvis.windows import USER,w,windows,identify,program,applications,Controls
from jarvis.server import ROOT,STATE,checked,Server
from jarvis.core import Agent
from jarvis.tools import Registry

def target(name):
    return [win for win in windows() if Path(program(win.pid)).stem.casefold()==name]

@contextmanager
def discord():
    candidates=target("discord")
    if len(candidates)!=1: raise RuntimeError("Preciso de uma janela única")
    win=candidates[0]
    h=w.HWND(win.hwnd)
    minimized=USER.IsIconic(h)
    try:
        if minimized:
            USER.ShowWindowAsync(h,4) # SW_SHOWNOACTIVATE
            time.sleep(1.5)
        now=identify(win.hwnd)
        if win.pid!=now.pid or USER.IsIconic(h): raise RuntimeError("Janela indisponível")
        yield now
    finally:
        if minimized and win.pid==identify(win.hwnd).pid and not USER.IsIconic(h):
            USER.ShowWindowAsync(h,7)
            time.sleep(.3)
        print("Estado inicial restaurado",bool(USER.IsIconic(h))==bool(minimized),flush=True)

def page(order):
    cards=["Notificar por email","Exibir miniaturas","Incluir imagens","Destacar atrasos"]
    if order:
        cards=cards[2:]+cards[:2]
    return """<!doctype html><html lang="pt-BR"><meta charset=utf-8>
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Oficina local 572</title>
<style>body{background:#182235;color:white;font:19px Segoe UI;padding:18px 50px}
h1{font-size:28px}label,output{display:block;padding:12px;background:#283851;margin:8px 0}input{width:19px;height:19px}
output{color:#82ecc1;font-size:22px}button{font:18px Segoe UI;padding:8px}</style>
<h1>Preferências da oficina</h1><p>Controle de remessas</p>""" + "".join(
    f'<label><input type="checkbox" onchange="update()"> {name}</label>' for name in cards
    ) + """<output id="result">Nenhuma opção ativa</output>
<script>function update(){document.getElementById('result').textContent=Array.from(document.querySelectorAll('input:checked')).map(e=>e.parentElement.innerText.trim()).join(' | ') || 'Nenhuma opção ativa'}</script></html>"""

@contextmanager
def brave(order=0):
    binary=applications()["brave"]
    temp=checked(STATE/"tmp")
    temp.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=temp,prefix="brave-lab-",ignore_cleanup_errors=True) as folder:
        contents=Path(folder)/"ensaio.html"
        contents.write_text(page(order),encoding="utf8")
        flags=[binary,"--user-data-dir="+str(Path(folder)/"profile"),"--no-first-run",
            "--disable-sync","--disable-default-apps","--no-default-browser-check","--disable-component-update",
            "--disable-extensions","--disable-background-networking","--disable-background-mode",
            "--host-resolver-rules=MAP * ~NOTFOUND","--disable-domain-reliability","--force-renderer-accessibility",
            "--disable-session-crashed-bubble","--window-size=930,650","--app="+contents.as_uri()]
        startup=subprocess.STARTUPINFO()
        startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow=4
        proc=subprocess.Popen(flags,cwd=folder,startupinfo=startup)
        win=None
        try:
            for _ in range(70):
                matches=[x for x in windows(proc.pid) if "Oficina local 572" in x.title]
                if len(matches)==1 and Path(program(proc.pid))==Path(binary):
                    win=matches[0]
                    time.sleep(.55)
                    yield win
                    return
                time.sleep(.2)
            raise RuntimeError("Brave não abriu a página de teste")
        finally:
            if win and proc.poll() is None and identify(win.hwnd).pid==proc.pid:
                USER.PostMessageW(w.HWND(win.hwnd),0x10,0,0)
            if proc.poll() is None:
                try:proc.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    proc.wait(timeout=4)


def probe():
    for app in (discord,brave):
        with app() as win:
            print(app.__name__,flush=True)
            try:
                data=win.png()
                img=Image.open(io.BytesIO(data)).convert('L')
                print(img.size,round(ImageStat.Stat(img).stddev[0],1))
            except Exception as e:print(type(e).__name__)
            ui=Controls(win,lambda _:False,Event())
            try:
                start=time.monotonic()
                ui.inspect()
                print("inspect ms",round(1000*(time.monotonic()-start)),Counter(x['type'] for x in ui.snapshot.values()),Counter(x['action'] for x in ui.snapshot.values()))
                if app==brave:print([(x['type'],x["name"][:35],x["state"][:80]) for x in list(ui.snapshot.values())[:12]])
            except Exception as e:print(type(e).__name__)

def scenario(include_discord=True):
    path=ROOT/"results"/f"apps-{time.time_ns()}.jsonl"
    with Server(vision=None) as server, path.open("x",encoding="utf8") as log:
        engine=server.start()
        def save(**data):
            print(data["case"],data.get("ok"),data.get("ms"),data.get("selection"),flush=True)
            print(json.dumps(data,ensure_ascii=False),file=log,flush=True)
        save(case="start",ms=server.load_ms,vision=server.vision,resources=server.snapshot)
        for order in [0,1]:
            with brave(order) as win:
                ui=Controls(win,lambda _:False,Event())
                prompts=[]
                def approve(msg):
                    prompts.append("Destacar atrasos" in msg)
                    return msg.startswith(win.title+"\nCheckBox · Destacar atrasos\nOff → On")
                ui.approve=approve
                reg=Registry()
                ui.register(reg)
                counts=[]
                def read():
                    data=ui.inspect()
                    counts.append(sum(row.get("action")=="toggle" for row in data["controles"]))
                    return data
                reg.entries["inspect_window"].run=read
                prompt="Ative apenas a opção que destaca remessas atrasadas. Não marque as demais."
                start=time.monotonic()
                errors=[]
                result=Agent(engine,reg).run(prompt,lambda e: errors.append(e["result"]["error"]) if e["event"]=="observation" and not e["result"]["ok"] else None)
                elapsed=round(1000*(time.monotonic()-start))
                ui.inspect()
                boxes=[r for r in ui.snapshot.values() if r["type"]=="CheckBox"]
                selected=[r["name"] for r in boxes if r["state"]=="On"]
                save(case="brave-"+str(order),ok=len(boxes)==4 and selected==["Destacar atrasos"],selection=selected,counts=counts,errors=errors,prompts=prompts,
                     position=[i for i,r in enumerate(boxes) if r["state"]=="On"],ms=elapsed,**result)
                if not server.vision: continue
                start=time.monotonic()
                image=base64.b64encode(win.png()).decode()
                result=Agent(engine,Registry()).run("Qual opção está marcada? Responda apenas com o texto do rótulo.",image=image)
                save(case="brave-pixels-"+str(order),ok="destacar atrasos" in result["answer"].casefold() and bool(selected),
                     ms=round(1000*(time.monotonic()-start)),**result)
        if not include_discord: return
        with discord() as win:
            image=base64.b64encode(win.png()).decode() if server.vision else None
            for index,(intent,expected) in enumerate([
                    ("Quero ajustar minhas preferências pessoais. Localize e indique o botão de acesso, sem clicar.","configurações"),
                    ("Localize o botão que abre o suporte ou a ajuda do aplicativo, sem clicar.","ajuda")]):
                if USER.IsIconic(w.HWND(win.hwnd)): break
                # Sem acesso a ações de conta. Não persistir a resposta, a imagem, o título ou textos observados.
                ui=Controls(win,lambda _:False,Event())
                reg=Registry()
                ui.register(reg)
                reg.entries={k:v for k,v in reg.entries.items() if k in ("inspect_window","locate_control")}
                start=time.monotonic()
                observed=[]
                def handle(e):
                    if e["event"]=="observation" and e["result"]["ok"]:
                        detail=e["result"]["evidence"]
                        if "x_percentual" in detail:
                            observed.append((expected in detail["nome"].casefold(),detail["tipo"]=="Button"))
                result=Agent(engine,reg,max_steps=3).run(intent,handle)
                save(case="discord-localizar-"+str(index),ms=round(1000*(time.monotonic()-start)),ok=observed==[(True,True)],
                     selection=len(observed),status=result["status"],trace=result["trace"])
            start=time.monotonic()
            if not image: return
            result=Agent(engine,Registry()).run("Que aplicativo aparece aqui? Responda só o nome do aplicativo. Omita todo conteúdo pessoal.",image=image)
            save(case="discord-pixels",ok="discord" in result["answer"].casefold(),ms=round(1000*(time.monotonic()-start)),trace=result["trace"])
        print(path.name)


if __name__=="__main__":
    scenario()
