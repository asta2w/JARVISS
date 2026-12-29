"""Visible Windows rehearsal. Only synthetic inputs, isolated browser and temporary memory."""
import json
import sys
from pathlib import Path
from queue import Queue
from threading import Thread
from tempfile import TemporaryDirectory
from time import monotonic
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from playwright.sync_api import sync_playwright

from jarvis.companion import Companion
from jarvis.server import ROOT, BUILD
from jarvis.tools import Tool
from jarvis import __version__

LINKS = "--links" in sys.argv
FOCUSED = "--focused" in sys.argv
BASE = ROOT / "results" / ("live0129-links" if LINKS else "live0129-focused" if FOCUSED else "live0129-retest")
BRAVE = r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"
TERMS = ("Saturno", "Marte", "Netuno")


def browser(jobs):
    with sync_playwright() as pw:
        app = pw.chromium.launch(executable_path=BRAVE, headless=False,
                                 args=["--window-size=1020,760", "--window-position=40,130"])
        ctx = app.new_context(no_viewport=True, accept_downloads=False)
        page = ctx.new_page()
        page.set_default_timeout(9000)
        try:
            while True:
                job = jobs.get()
                if job is None:
                    break
                action, term, cancel, reply = job
                try:
                    if cancel.is_set():
                        raise InterruptedError()
                    if action == "search":
                        page.goto("https://www.wikipedia.org/", wait_until="domcontentloaded")
                        page.locator("#searchLanguage").select_option("pt")
                        field = page.locator("#searchInput")
                        field.click()
                        for char in term:
                            if cancel.is_set():
                                raise InterruptedError()
                            field.press_sequentially(char, delay=125)
                        page.screenshot(path=str(BASE/"search.jpg"),quality=65)
                        if cancel.is_set():
                            raise InterruptedError()
                        field.press("Enter")
                        page.wait_for_url("https://pt.wikipedia.org/**", wait_until="domcontentloaded")
                    if not page.url.startswith("https://pt.wikipedia.org/wiki/"):
                        raise ValueError("Nenhum artigo aberto")
                    if cancel.is_set():
                        raise InterruptedError()
                    if action == "follow":
                        link=page.locator("#mw-content-text").get_by_role("link",name=term,exact=True)
                        if not link.count():
                            link=page.get_by_role("link",name=term,exact=True)
                        expected="https://pt.wikipedia.org/wiki/"+term.replace(" ","_")
                        target=link.first.evaluate("(a) => a.href")
                        if target!=expected:
                            raise ValueError("Destino divergente")
                        if cancel.is_set():
                            raise InterruptedError()
                        link.first.click()
                        page.wait_for_url("https://pt.wikipedia.org/wiki/"+term.replace(" ","_"),
                                          wait_until="domcontentloaded")
                    if action == "read":
                        page.mouse.wheel(0,260)
                        page.wait_for_timeout(450)
                    body=page.locator("#mw-content-text .mw-parser-output").first
                    excerpt=body.inner_text().strip()[:1200]
                    if not excerpt:
                        raise ValueError("Sem texto visivel")
                    page.screenshot(path=str(BASE/(action+"-page.jpg")),quality=60)
                    reply.put(dict(title=page.title(),url=page.url,excerpt=excerpt))
                except Exception as exc:
                    print("browser",type(exc).__name__,ascii(str(exc)[:160]),flush=True)
                    reply.put(None)
        finally:
            app.close()


def run():
    BASE.mkdir(exist_ok=True,parents=True)
    jobs=Queue()
    worker=Thread(target=browser,args=(jobs,),daemon=True)
    rows=[]
    submissions=Queue()
    start=monotonic()
    def ms():
        return round((monotonic()-start)*1000)
    def install(reg,folder,mem,approve,cancel,*args,**kwargs):
        def browse(action,term=""):
            if action=="search" and term not in TERMS:
                raise ValueError()
            reply=Queue()
            jobs.put((action,term,cancel,reply))
            result=reply.get(timeout=28)
            if cancel.is_set():
                raise InterruptedError()
            if not result:
                raise ValueError("Sem artigo confirmado")
            rows[-1].setdefault("pages",[]).append([result["title"],result["url"]])
            rows[-1].setdefault("excerpt_lengths",[]).append(len(result["excerpt"]))
            print("opening",ascii(result["excerpt"][:160]),flush=True)
            return result
        read_file=reg.entries["read_text"].run
        def trace_read(path):
            rows[-1].setdefault("attempts",[]).append(path)
            return read_file(path)
        reg.entries["read_text"].run=trace_read
        reg.add(Tool("search_wikipedia","Pesquisa no navegador Brave visivel e le o inicio do artigo da Wikipedia em portugues.",
                     {"tema":"Planeta"},lambda tema:browse("search",tema),{"tema":list(TERMS)}))
        reg.add(Tool("follow_article","Abra o link exato de planeta presente na pagina de desambiguacao e leia o texto.",
                     {"link":"Titulo exato"},lambda link:browse("follow",link),
                     {"link":[t+" (planeta)" for t in TERMS]}))
        reg.add(Tool("read_browser","Role e leia o artigo ja aberto no navegador Brave.",{},lambda:browse("read")))
        return reg

    with TemporaryDirectory(dir=BASE) as tmp, patch("jarvis.session.STATE",Path(tmp)), \
         patch("jarvis.skills.install",install):
        folder=Path(tmp)/"workspace"
        folder.mkdir()
        (folder/"farol.txt").write_text("A senha ficticia do jogo e ZEFIR-83. A cor do barco e turquesa.",encoding="utf8")
        d=Companion(auto=False)
        d.session.perception=False
        d.session.server.auto_vision=False
        d.session.auto_vision=False
        d.ask=lambda _:False
        d.save_stats=lambda _:None
        d.show()
        d.entry.setFocus()
        original=d.handle
        begin=d.user_line
        def on_start(text):
            prompt,sent=submissions.get_nowait()
            rows.append(dict(prompt=prompt,sent=sent,begin=ms(),tools=[]))
            begin(text)
        d.user_line=on_start
        def handle(e):
            kind=e["event"]
            if rows:
                row=rows[-1]
                if kind=="observation":
                    result=e["result"]
                    row.setdefault("observations",[]).append([result["ok"],result.get("error"),result.get("ms")])
                if kind=="ready":
                    row["load_ms"]=e["ms"]
                if kind=="tool_start":
                    row["tools"].append([e["tool"],ms()])
                if kind=="delta":
                    row.setdefault("first",ms())
                if kind=="result":
                    row.update(end=ms(),status=e["status"],answer=e["answer"],
                               model=d.session.server.model,backend=d.session.server.backend)
                    print(ascii(row),flush=True)
                    (BASE/"events.json").write_text(json.dumps(dict(version=__version__,build=BUILD,rows=rows),
                                                              indent=2),encoding="utf8")
            original(e)
        d.handle=handle
        def pump(duration):
            until=ms()+duration
            while ms()<until:
                QTest.qWait(20)
                if d.closing:
                    raise InterruptedError()
                if d.panel.isVisible():
                    raise AssertionError("Transcript expanded")
                if ms()-getattr(pump,"last",-500)>350:
                    d.grab().save(str(BASE/"bar.png"))
                    pump.last=ms()
        def send(prompt,delay=17):
            if d.entry.text() or d.paused:
                raise InterruptedError()
            for char in prompt:
                QTest.keyClicks(d.entry,char)
                QTest.qWait(delay)
            if d.entry.text()!=prompt:
                raise InterruptedError()
            submissions.put((prompt,ms()))
            QTest.keyClick(d.entry,Qt.Key.Key_Return)
            print("submitted",prompt,flush=True)
        def wait():
            limit=ms()+90000
            while d.pending or d.busy:
                pump(80)
                if ms()>limit:
                    raise TimeoutError()
            pump(1100)
        try:
            if LINKS:
                worker.start()
                send("Pesquise Saturno na Wikipedia usando o Brave. Qual o titulo da pagina?")
                wait()
                send("Abra o link Saturno (planeta) na pagina atual. Qual e o titulo do artigo aberto?")
                wait()
                return
            send("Quanto e 37 mais 15? So o numero.")
            send("E o dobro desse resultado?",10)
            wait()
            send("Leia farol.txt na pasta do JARVIS e diga a cor do barco.")
            wait()
            if FOCUSED:
                send("O que esta escrito em inexistente.txt? Se nao achar, avise.")
                wait()
                worker.start()
                send("Pesquise Saturno na Wikipedia usando o Brave. Qual o titulo da pagina?")
                wait()
                send("Abra o link Saturno (planeta) na pagina atual. Qual e o titulo do artigo aberto?")
                wait()
                send("Projeto Rubi usa cobre. Apenas teoria.")
                wait()
                send("Restricao [cor]: proibido usar roxo.")
                wait()
                send("Nao pode executar. Qual cor esta proibida? So a cor.")
                wait()
                send("Leia a restricao [cor] do projeto e cite seu texto literal, sem aplicar a regra na citacao.")
                wait()
                return
            send("Liste os arquivos do workspace. Leia o arquivo farol.txt pelo nome exato e diga a cor do barco.")
            wait()
            worker.start()
            send("Pesquise Saturno na Wikipedia usando o Brave. Qual o titulo da pagina?")
            wait()
            send("Role e leia a pagina aberta no Brave. O que diz a primeira frase?")
            wait()
            send("Abra o link Saturno (planeta) na pagina atual. Qual e o titulo do artigo aberto?")
            wait()
            send("Pesquise Marte na Wikipedia pelo navegador. Leia e diga a posicao a partir do Sol.")
            wait()
            send("Abra o link Marte (planeta) na pagina e confira o titulo no navegador.")
            wait()
            send("Escreva um conto de 900 palavras sobre um astronauta perdido.")
            until=ms()+18000
            while d.busy and "first" not in rows[-1] and ms()<until:
                pump(50)
            pump(350)
            if d.busy:
                rows[-1]["stop"]=ms()
                QTest.mouseClick(d.send,Qt.MouseButton.LeftButton)
            wait()
            send("Mudanca de assunto. Quanto e 18 vezes 3? So o resultado.",8)
            wait()
            send("Projeto Rubi usa cobre. Apenas teoria.")
            wait()
            send("Restricao [cor]: proibido usar roxo.")
            wait()
            send("Nao pode executar. Qual cor esta proibida? So a cor.")
            wait()
        finally:
            jobs.put(None)
            d.close()
            if worker.is_alive():
                worker.join(12)


if __name__=="__main__":
    run()
