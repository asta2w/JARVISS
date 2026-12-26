"""Build local. Os pesos ficam nas instalações existentes."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
from PIL import Image,ImageDraw

root=Path(__file__).absolute().parents[1]
work=root/"work"/"build"
if root.drive.upper()!="C:" or shutil.disk_usage(root).free<12*1024**3:
    raise SystemExit("Sem espaço para o build no C.")
work.mkdir(parents=True,exist_ok=True)
icon=Image.new("RGBA",(256,256))
pen=ImageDraw.Draw(icon)
pen.ellipse((2,2,253,253),fill="#102932")
pen.arc((5,5,250,250),115,350,fill="#7bebce",width=12)
pen.rounded_rectangle((45,74,211,183),radius=49,fill="#7bebce")
for x in (88,145):
    pen.rounded_rectangle((x,102,x+23,155),radius=11,fill="#102932")
icon.save(work/"jarvis.ico")
env={**os.environ,"PYINSTALLER_CONFIG_DIR":str(work/"cache"),"TMP":str(work),"TEMP":str(work)}
fx=Path("C:/Windows/Microsoft.NET/Framework64/v4.0.30319")
(root/"state"/"tmp").mkdir(parents=True,exist_ok=True)
subprocess.run([str(fx/"csc.exe"),"/nologo","/target:exe","/platform:x64","/optimize+",
                "/out:"+str(root/"runtime"/"Access.exe"),"/r:"+str(fx/"System.Drawing.dll"),"/r:"+str(fx/"System.Web.Extensions.dll"),
                *["/r:"+str(fx/"WPF"/(name+".dll")) for name in ("UIAutomationClient","UIAutomationTypes","WindowsBase")],
                str(root/"scripts"/"Access.cs")],check=True,cwd=root,env=env)
args=[sys.executable,"-m","PyInstaller","--noconfirm","--log-level","WARN","--onefile","--windowed",
      "--name","JARVIS","--icon",str(work/"jarvis.ico"),"--specpath",str(work),"--distpath",str(work/"bin"),
      "--workpath",str(work/"obj"),"--runtime-tmpdir",str(root/"state"/"tmp"),
      "--add-data",str(root/"scripts"/"controls.ps1")+";scripts","--exclude-module","tkinter",
      "--exclude-module","numpy","--exclude-module","matplotlib","--exclude-module","scipy","--exclude-module","torch"]
if (root/"runtime"/"Access.exe").exists():
    args.extend(["--add-binary",str(root/"runtime"/"Access.exe")+";runtime"])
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
output=root/"JARVIS.exe"
if output.exists() and not (work/"previous.sha256").exists():
    raise SystemExit("Executável já existente sem identificação.")
import hashlib
if output.exists() and hashlib.sha256(output.read_bytes()).hexdigest()!=(work/"previous.sha256").read_text():
    raise SystemExit("Executável modificado fora do build.")
(work/"bin"/"JARVIS.exe").replace(output)
digest=hashlib.sha256(output.read_bytes()).hexdigest()
(work/"previous.sha256").write_text(digest)
print(output.name,output.stat().st_size,digest)
