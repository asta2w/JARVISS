"""Instala apenas o motor oficial fixado. Nunca instala ou altera modelos."""
import argparse
import hashlib
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).absolute().parents[1]
BUILD = "b13721"
DIGEST = {
    "vulkan": "3f70ff3e095674ff18579206c09eaf1a19f662b59fdea535fca6d7a589bdc2f5",
    "cpu": "70a96c31253011ed1950834ecb530e59a69054539a57d09ac87f83ca1ceea9a4",
}


def install(backend):
    base = ROOT / "runtime"
    dest = base / f"{BUILD}-{backend}"
    if ROOT.drive.upper() != "C:" or base.is_symlink() or base.is_junction():
        raise ValueError("Pasta local inválida")
    if dest.exists():
        print("Motor já presente. Nenhum arquivo substituído.")
        return
    if shutil.disk_usage(ROOT).free < 10 * 1024**3 + 300 * 1024**2:
        raise RuntimeError("Espaço insuficiente para preservar 10 GiB")
    base.mkdir(exist_ok=True)
    url = f"https://github.com/ggml-org/llama.cpp/releases/download/{BUILD}/llama-{BUILD}-bin-win-{backend}-x64.zip"
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        with urllib.request.urlopen(url, timeout=45) as response:
            data = response.read(40_000_000)
        if hashlib.sha256(data).hexdigest() != DIGEST[backend]:
            raise ValueError("Hash do runtime incorreto")
        archive = Path(tmp) / "llama.zip"
        archive.write_bytes(data)
        stage = Path(tmp) / "build"
        stage.mkdir()
        with zipfile.ZipFile(archive) as z:
            if sum(x.file_size for x in z.infolist()) > 240 * 1024**2:
                raise ValueError("Pacote grande demais")
            for info in z.infolist():
                name = Path(info.filename).name
                if info.is_dir() or ":" in name or name in ("", ".", ".."):
                    continue
                if name.lower().endswith(".dll") or name in ("llama-server.exe", "llama-bench.exe") or "license" in name.lower() or "notice" in name.lower():
                    with (stage / name).open("xb") as out:
                        out.write(z.read(info))
        if not all((stage / f"llama-{name}.exe").exists() for name in ("bench", "server")):
            raise ValueError("Pacote incompleto")
        stage.rename(dest)
        print(dest.name, "SHA-256 OK", sum(f.stat().st_size for f in dest.iterdir()), "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("backend", choices=DIGEST, default="vulkan", nargs="?")
    install(parser.parse_args().backend)
