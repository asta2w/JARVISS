"""Abre o binário, observa somente a sua janela, confirma o motor e fecha os processos próprios."""
import subprocess
import time
import json
from pathlib import Path
from jarvis.windows import windows, program, USER, w
from jarvis.server import ROOT, STATE, HIDDEN


def run():
    exe=ROOT/"JARVIS.exe"
    diag=STATE/"diagnostico.jsonl"
    cursor=diag.stat().st_size if diag.exists() else 0
    if any(Path(program(x.pid))==exe for x in windows()):
        raise RuntimeError("Já aberto")
    start=time.monotonic()
    p=subprocess.Popen([str(exe),"--chat"],cwd=ROOT,creationflags=HIDDEN)
    target=None
    submitted=False
    try:
        for _ in range(180):
            if p.poll() is not None: raise RuntimeError(p.returncode)
            if not target:
                target=next((x for x in windows() if Path(program(x.pid))==exe and "Conversa local" in x.title),None)
                if target:
                    print("Janela",round(time.monotonic()-start,2),"s",flush=True)
            if target and diag.exists() and diag.stat().st_size>cursor:
                with diag.open("rb") as fp:
                    fp.seek(cursor)
                    rows=[json.loads(line) for line in fp]
                if not submitted and any(row["type"]=="prime" for row in rows):
                    target.check()
                    assert Path(program(target.pid))==exe
                    handle=w.HWND(target.hwnd)
                    # Mensagens restritas ao próprio HWND do executável de teste.
                    for ch in "Quanto e 72 vezes 3?":
                        USER.PostMessageW(handle,0x0102,ord(ch),1)
                    USER.PostMessageW(handle,0x0100,13,0x001c0001)
                    USER.PostMessageW(handle,0x0101,13,0xc01c0001)
                    submitted=True
                if any(row["type"]=="turn" for row in rows):
                    print(rows,flush=True)
                    time.sleep(.4)
                    (ROOT/"results"/"executavel.png").write_bytes(target.png())
                    assert rows[-1]["status"]=="answered" and rows[-1]["outputs"]>0
                    return
                if time.monotonic()-start>37:
                    print(rows,flush=True)
                    (ROOT/"results"/"executavel.png").write_bytes(target.png())
                    raise TimeoutError("Sem turno confirmado")
            time.sleep(.4)
        raise TimeoutError("Sem carregamento confirmado")
    finally:
        if target and Path(program(target.pid))==exe:
            USER.PostMessageW(w.HWND(target.hwnd),0x10,0,0)
        print("Encerrou",p.wait(timeout=12))


if __name__=="__main__":
    run()
