import json
import urllib.request
from urllib.parse import urlsplit
from typing import Protocol

class Engine(Protocol):
    def complete(self, messages: list, tools: list) -> dict: ...

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

class LocalEngine:
    def __init__(self, url="http://127.0.0.1:8080", model="local", timeout=60):
        p = urlsplit(url)
        if p.scheme != "http" or p.hostname not in ("127.0.0.1", "::1") or p.username or p.password or p.query or p.fragment or p.path not in ("", "/"):
            raise ValueError("Somente servidor HTTP loopback explícito.")
        self.url = url.rstrip("/") + "/v1/chat/completions"
        self.model, self.timeout = model, timeout
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def complete(self, messages, tools):
        body = dict(model=self.model, messages=messages, temperature=0, max_tokens=512, stream=False)
        if tools:
            body.update(tools=tools, tool_choice="auto")
        req = urllib.request.Request(self.url, data=json.dumps(body).encode(), headers={"Content-Type":"application/json"})
        with self.opener.open(req, timeout=self.timeout) as response:
            data = json.loads(response.read(4_000_000))
        msg = data["choices"][0]["message"]
        if not isinstance(msg, dict) or msg.get("role") != "assistant":
            raise ValueError("Resposta do modelo inválida.")
        return msg
