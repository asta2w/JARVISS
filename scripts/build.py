"""Build local. Os pesos ficam nas instalações existentes."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
from PIL import Image

root=Path(__file__).absolute().parents[1]
work=root/"work"/"build"
if root.drive.upper()!="C:" or shutil.disk_usage(root).free<12*1024**3:
    raise SystemExit("Sem espaço para o build no C.")
work.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(root))
from PySide6.QtWidgets import QApplication
from jarvis.visual import emblem
app=QApplication(["build","-platform","offscreen"])
if not emblem().save(str(work/"jarvis.png")): raise RuntimeError("Ícone indisponível")
with Image.open(work/"jarvis.png") as icon:
    icon.save(work/"jarvis.ico")
env={**os.environ,"PYINSTALLER_CONFIG_DIR":str(work/"cache"),"TMP":str(work),"TEMP":str(work)}
worker=(work if "--versioned" in sys.argv else root/"runtime")/"Access.exe"
fx=Path("C:/Windows/Microsoft.NET/Framework64/v4.0.30319")
(root/"state"/"tmp").mkdir(parents=True,exist_ok=True)
subprocess.run([str(fx/"csc.exe"),"/nologo","/target:exe","/platform:x64","/optimize+",
                "/out:"+str(worker),"/r:"+str(fx/"System.Drawing.dll"),"/r:"+str(fx/"System.Web.Extensions.dll"),
                *["/r:"+str(fx/"WPF"/(name+".dll")) for name in ("UIAutomationClient","UIAutomationTypes","WindowsBase")],
                str(root/"scripts"/"Access.cs")],check=True,cwd=root,env=env)
args=[sys.executable,"-m","PyInstaller","--noconfirm","--log-level","WARN","--onefile","--windowed",
      "--name","JARVIS","--icon",str(work/"jarvis.ico"),"--specpath",str(work),"--distpath",str(work/"bin"),
      "--workpath",str(work/"obj"),"--runtime-tmpdir",str(root/"state"/"tmp"),
      "--add-data",str(root/"scripts"/"ocr.ps1")+";scripts","--add-data",str(root/"scripts"/"controls.ps1")+";scripts","--exclude-module","tkinter",
      "--exclude-module","numpy","--exclude-module","matplotlib","--exclude-module","scipy","--exclude-module","torch"]
if worker.exists():
    args.extend(["--add-binary",str(worker)+";runtime"])
pointer=root/"runtime"/"automation"
if not (pointer/"pyautogui"/"__init__.py").is_file():
    raise SystemExit("Instale scripts/pointer.lock no destino runtime/automation")
args.extend(["--paths",str(pointer),"--hidden-import","pyautogui"])
args.append(str(root/"launcher.py"))
with (work/"build.log").open("w",encoding="utf8") as f:
    result=subprocess.run(args,cwd=root,env=env,stdout=f,stderr=subprocess.STDOUT)
if result.returncode:
    print((work/"build.log").read_text(encoding="utf8",errors="replace")[-1800:])
    sys.exit(result.returncode)
if "--versioned" in sys.argv:
    import hashlib
    from jarvis import __version__
    output=root/f"JARVIS-{__version__}.exe"
    # Nunca substituir uma versão instalada durante um ensaio.
    with (work/"bin"/"JARVIS.exe").open("rb") as source, output.open("xb") as destination:
        shutil.copyfileobj(source,destination)
    digest=hashlib.sha256(output.read_bytes()).hexdigest()
    (work/f"{__version__}.sha256").write_text(digest)
    print(output.name,output.stat().st_size,digest)
    sys.exit(0)
output=root/"JARVIS.exe"
if output.exists() and not (work/"previous.sha256").exists():
    raise SystemExit("Executável já existente sem identificação.")
import hashlib
if output.exists() and hashlib.sha256(output.read_bytes()).hexdigest()!=(work/"previous.sha256").read_text():
    raise SystemExit("Executável modificado fora do build.")
checksum=work/"previous.sha256"
try:
    (work/"bin"/"JARVIS.exe").replace(output)
except PermissionError:
    from jarvis import __version__
    output=root/f"JARVIS-{__version__}.exe"
    checksum=work/f"{__version__}.sha256"
    if output.exists() and (not checksum.exists() or hashlib.sha256(output.read_bytes()).hexdigest()!=checksum.read_text()):
        raise SystemExit("Destino alternativo não reconhecido")
    (work/"bin"/"JARVIS.exe").replace(output)
digest=hashlib.sha256(output.read_bytes()).hexdigest()
checksum.write_text(digest)
print(output.name,output.stat().st_size,digest)
