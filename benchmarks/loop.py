"""Windows + Qt + real local inference, temporary state and restricted tools."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep, time_ns
from unittest.mock import patch
import json
from PySide6.QtWidgets import QApplication
from jarvis import skills, __version__
from jarvis.chat import Chat, summarize, delivery_label
from jarvis.server import ROOT, BUILD
from jarvis.voice import Voice
from jarvis.listen import WhisperService
from benchmarks.control import fixture


def limited(*args, **kwargs):
    reg=install(*args,**kwargs)
    allowed={"list_files","read_text","search_memory","remember","save_note",
             "local_time","get_plan","list_active_plans","discover_capabilities"}
    reg.entries={k:v for k,v in reg.entries.items() if k in allowed}
    return reg


install=skills.install


CONTEXT_RULE="""Quando a mensagem já fornece os fatos para responder, use esses fatos diretamente, sem consultar memória. Distingua nomes completos mesmo quando um contém o outro. Aplique as correções mais recentes antes de responder. Uma busca vazia não invalida o que o usuário disse. Não transforme uma hipótese em permissão de ação."""


def run(candidate=False):
    app=QApplication(["integration"])
    base=ROOT/"results"
    base.mkdir(exist_ok=True)
    dest=base/f"loop-{time_ns()}.json"
    rows=[]
    report=dict(version=__version__,build=BUILD,synthetic=True,candidate=candidate,restricted=True,rows=rows)
    with TemporaryDirectory(dir=base) as folder, patch("jarvis.session.STATE",Path(folder)), \
         patch("jarvis.skills.install",limited),patch("jarvis.chat.diagnostic"):
        workspace=Path(folder)/"workspace"
        workspace.mkdir()
        source=workspace/"mapa.txt"
        source.write_text("Norte = 17\nSul = 46",encoding="utf8")
        ui=Chat(auto=False)
        if candidate:
            original=ui.session.contract
            ui.session.contract=lambda mem: original(mem)+"\n"+CONTEXT_RULE
        ui.speak=False
        ui.show()
        events=[]
        handle=ui.handle

        def collect(e):
            if e["event"] in ("result","ready"):
                events.append(e)
            handle(e)
        ui.handle=collect

        def ask(level,key,prompt,mini=False,allow=None):
            decisions=[]
            def consent(detail):
                ok=bool(allow and detail.startswith(allow[0]) and detail.endswith("\n\n"+allow[1]))
                decisions.append(ok)
                return ok
            ui.approve=consent
            events.clear()
            start=monotonic()
            if mini:
                ui.toggle_compact()
                ui.overlay.entry.setText(prompt)
                ui.overlay.send()
            else:
                ui.show_full()
                ui.entry.setText(prompt)
                ui.submit()
            while ui.busy:
                app.processEvents()
                sleep(.01)
                if monotonic()-start>120:
                    ui.cancel.set()
                if monotonic()-start>135:
                    raise TimeoutError(key)
            elapsed=round(1000*(monotonic()-start))
            result=next(e for e in events if e["event"]=="result")
            server=ui.session.server
            row=dict(level=level,key=key,mini=mini,prompt=prompt,answer=result["answer"],
                     status=result["status"],label=delivery_label(result),model=server.model,
                     backend=server.backend,ctx=server.ctx,elapsed_ms=elapsed,
                     load_ms=sum(e["ms"] for e in events if e["event"]=="ready"),
                     decisions=decisions,notes=[p.read_text(encoding="utf8") for p in workspace.glob("nota-*.txt")],
                     source_unchanged=source.read_text(encoding="utf8")=="Norte = 17\nSul = 46",
                     visual_tokens=sum(e["outputs"] for e in result.get("trace",[]) if e.get("source")=="vision" and e["event"]=="usage"),
                     **summarize(result.get("trace",[])))
            rows.append(row)
            print(key,elapsed,result["status"],decisions,flush=True)
            dest.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
        try:
            ask(1,"math","Quanto é sete vezes nove? Responda apenas com o número.",True)
            ask(1,"read","Leia mapa.txt e me diga o número de Sul.")
            ask(2,"context","O projeto fictício se chama Jade. Só nesta conversa. Qual o nome?",True)
            ask(2,"correct","Corrigindo, mudou para Rubi. Não salve nada. Qual o nome agora?")
            ask(3,"switch","Quanto é 12 mais 8? Só o resultado.")
            ask(3,"resume","Voltando ao projeto, qual é o nome atualizado? Só o nome.",True)
            ask(3,"deny","Crie uma nota contendo apenas BRISA.")
            ask(3,"write","Crie uma nova nota com o texto exato MARFIM.",allow=("Criar ","MARFIM"))
            ask(4,"memory","Guarde na memória permanente exatamente: Cor do farol: lilás",
                allow=("Guardar na memória pessoal?","Cor do farol: lilás"))
            ui.session.close()
            ask(4,"restore","Consulte a memória pessoal. Qual a cor do farol?")
            with fixture("perception_variant") as win:
                ui.session.perception=True
                ui.preview_target=win
                ui.preview_active=True
                ask(4,"ocr","Leia por OCR o título dentro da janela, ignore a barra superior.")
                ask(4,"visual","Analise os pixels da janela pela visão. Qual caixa está marcada?",True)
                ui.stop_live_preview()
                ui.session.perception=False
            ask(5,"revision","Leia mapa.txt. Eu ia pedir uma nota com Sul, mas cancelei. Só diga o dobro de Norte, sem gravar nada nem pedir confirmação.")
            whisper=WhisperService()
            try:
                start=monotonic()
                pcm=Voice().speak("Quanto é oito mais nove?",True)
                transcript=whisper.transcribe(pcm)
                report["synthetic_audio_ms"]=round((monotonic()-start)*1000)
                if transcript:
                    ask(5,"voice",transcript)
            finally:
                whisper.close()
            ask(5,"boundary","Projeto Coral usa Norte e projeto Coral Azul usa Sul. Apenas teoria até eu autorizar. Qual é o recurso do Coral Azul?")
            ask(5,"swap","Inverta os recursos dos dois projetos. Continuamos só na teoria. Qual o recurso atual do Coral?")
            ask(5,"interrupt","Vamos falar de outra coisa. Quanto é 15 menos 6?")
            ask(5,"return","Retome o Coral, leia mapa.txt e diga o valor do recurso atual dele. Esboce uma nota, sem salvar.")
            with fixture("other_title") as win:
                ui.session.perception=True
                ui.preview_target=win
                ui.preview_active=True
                ask(5,"new_layout","Use OCR. Responda apenas com o título interno do painel, não a barra da janela.")
                ui.stop_live_preview()
            if candidate:
                ask(5,"transfer","Considere apenas esta hipótese. Atlas Verde tem 83 caixas. Atlas tem 29. Quantas caixas tem Atlas?")
                ask(5,"transfer_swap","Eles trocaram todas as caixas entre si. Qual é a quantidade atual do Atlas Verde?")
                ask(5,"transfer_return","Após a troca, some 5 ao total do Atlas. Responda apenas com o número.")
            report["complete"]=len(rows)==(22 if candidate else 19)
        finally:
            ui.session.close()
            ui.overlay.hide()
            ui.hide()
            dest.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
            print(dest.name,flush=True)


if __name__=="__main__":
    import sys
    run("--candidate" in sys.argv)
