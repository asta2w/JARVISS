"""Instalação manual opcional dos componentes de reconhecimento PT-BR."""
from pathlib import Path
import hashlib
import shutil
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).absolute().parents[1]
PACKAGES = {
    "vosk.whl": ("https://files.pythonhosted.org/packages/c0/4c/deb0861f7da9696f8a255f1731bb73e9412cca29c4b3888a3fcb2a930a59/vosk-0.3.45-py3-none-win_amd64.whl",
                  "6994ddc68556c7e5730c3b6f6bad13320e3519b13ce3ed2aa25a86724e7c10ac"),
    "pt.zip": ("https://alphacephei.com/vosk/models/vosk-model-small-pt-0.3.zip",
               "6e1ce909032e1afa7a88e68a3d628ecafff302bdf195befab308826c395e93b7"),
}


def main():
    base = ROOT/"runtime"
    dest = base/"voice"
    if ROOT.drive != "C:" or base.is_junction() or base.is_symlink():
        raise RuntimeError("Raiz inválida")
    if dest.exists():
        print("Voz já instalada. Nenhum download.")
        return
    if shutil.disk_usage(ROOT).free < 10*1024**3+250*1024**2:
        raise RuntimeError("Sem margem no C")
    base.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        stage = Path(tmp)/"voice"
        for name,(url,digest) in PACKAGES.items():
            archive = ROOT/"state"/"voz-instalacao"/name
            if not archive.exists():
                archive = Path(tmp)/name
                with urllib.request.urlopen(url, timeout=120) as response:
                    archive.write_bytes(response.read(35_000_000))
            if hashlib.sha256(archive.read_bytes()).hexdigest()!=digest:
                raise ValueError("Hash divergente")
            with zipfile.ZipFile(archive) as z:
                for entry in z.infolist():
                    path = Path(entry.filename)
                    if entry.is_dir() or (name.endswith(".whl") and path.suffix != ".dll"):
                        continue
                    if path.anchor or ".." in path.parts or ":" in entry.filename:
                        raise ValueError("Caminho inválido")
                    target = stage/path
                    target.parent.mkdir(exist_ok=True, parents=True)
                    with target.open("xb") as f:
                        f.write(z.read(entry))
        stage.rename(dest)
        print("Voz local instalada.")


if __name__=="__main__":
    main()
