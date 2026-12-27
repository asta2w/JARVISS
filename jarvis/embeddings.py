"""Explicit, experimental Nomic CPU backend; never starts in normal chat."""
import hashlib
import http.client
import json
import os
import secrets
import socket
import subprocess
import time
from pathlib import Path
from .server import BUILD, ROOT, HIDDEN, PS, checked, guard, job_handle, resources

SHA = "970aa74c0a90ef7482477cf803618e776e173c007bf957f635f1015bfcfef0e6"
SIZE = 274290656
ALIAS = "nomic-local"


class Nomic:
    def __init__(self):
        self.proc = self.job = None
        self.port = None
        self.key = secrets.token_hex(32)

    def _request(self, method, path, data=None, timeout=15):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        try:
            conn.request(method, path, body=json.dumps(data) if data is not None else None,
                         headers={"Authorization": "Bearer " + self.key, "Content-Type": "application/json"})
            response = conn.getresponse()
            if response.status != 200:
                raise RuntimeError("Local embedding endpoint failed")
            raw = response.read(2 * 1024 * 1024 + 1)
            if len(raw) > 2 * 1024 * 1024:
                raise ValueError("Embedding response too large")
            return json.loads(raw)
        finally:
            conn.close()

    def __enter__(self):
        # Benchmark only, never start alongside known games or another engine.
        games = subprocess.check_output([PS, "-NoProfile", "-NonInteractive", "-Command",
            "if (Get-Process -ErrorAction SilentlyContinue | Where-Object {$_.ProcessName -match 'RobloxPlayer|Ride|Cyberpunk|JARVIS'}) { 'busy' }"],
            creationflags=HIDDEN, timeout=10)
        if b"busy" in games:
            raise RuntimeError("Close games and JARVIS before the isolated benchmark")
        guard(resources())
        binary = checked(ROOT / "runtime" / (BUILD + "-cpu") / "llama-server.exe")
        model = checked(Path.home() / ".ollama" / "models" / "blobs" / ("sha256-" + SHA))
        if not binary.is_file() or not model.is_file() or model.stat().st_size != SIZE:
            raise RuntimeError("Expected local Nomic or CPU runtime missing; no download")
        with model.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != SHA:
                raise RuntimeError("Nomic hash mismatch")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.port = sock.getsockname()[1]
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("LLAMA_", "GGML_"))}
        env["LLAMA_API_KEY"] = self.key
        args = [str(binary), "-m", str(model), "--alias", ALIAS, "--offline", "--host", "127.0.0.1",
                "--port", str(self.port), "--no-webui", "--no-agent", "--no-slots", "--no-warmup",
                "--embedding", "--pooling", "mean", "-np", "1", "-ngl", "0", "-t", "2", "-c", "2048"]
        try:
            self.proc = subprocess.Popen(args, cwd=binary.parent, env=env, creationflags=HIDDEN,
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.job = job_handle(self.proc)
            deadline = time.monotonic() + 45
            while time.monotonic() < deadline:
                if self.proc.poll() is not None:
                    raise RuntimeError("Nomic process exited")
                try:
                    if any(x["id"] == ALIAS for x in self._request("GET", "/v1/models", timeout=0.5)["data"]):
                        return self
                except (OSError, RuntimeError, http.client.HTTPException):
                    time.sleep(0.15)
            raise TimeoutError("Nomic startup timed out")
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def __call__(self, texts, *, query=False):
        if self.proc is None or self.proc.poll() is not None:
            raise RuntimeError("Nomic backend is not running")
        if not 1 <= len(texts) <= 8 or any(not isinstance(t, str) or len(t) > 2000 for t in texts):
            raise ValueError("Invalid embedding input")
        prefix = "search_query: " if query else "search_document: "
        # Separate requests bound the context used per document.
        vectors = []
        for text in texts:
            data = self._request("POST", "/v1/embeddings", {"model": ALIAS, "input": prefix + text})
            vector = data["data"][0]["embedding"]
            if len(vector) != 768:
                raise ValueError("Unexpected Nomic dimension")
            vectors.append(vector)
        return vectors

    def __exit__(self, *_):
        try:
            if self.proc is not None:
                if self.proc.poll() is None:
                    self.proc.terminate()
                self.proc.wait(timeout=5)
        finally:
            if self.job:
                import ctypes
                ctypes.windll.kernel32.CloseHandle(self.job)
            self.proc = self.job = None
