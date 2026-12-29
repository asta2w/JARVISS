import http.client
import json
import socket
from threading import Event, Thread
from time import monotonic
from urllib.parse import urlsplit


class LocalEngine:
    def __init__(self, url="http://127.0.0.1:8080", model="local", timeout=60, key=None):
        p = urlsplit(url)
        if (p.scheme != "http" or p.hostname not in ("127.0.0.1", "::1") or p.username is not None
                or p.password is not None or p.query or p.fragment or p.path not in ("", "/")):
            raise ValueError("Somente servidor HTTP loopback explícito.")
        self.host, self.port, self.key = p.hostname, p.port or 80, key
        self.model, self.timeout = model, timeout

    def complete(self, messages, tools):
        return self.request(messages, tools, Event(), None)

    def stream(self, messages, tools, cancel, callback):
        return self.request(messages, tools, cancel, callback)

    def prime(self,messages,tools,cancel):
        # Uma geração descartável compila os kernels e aquece o prefixo do chat.
        # Nenhuma ferramenta é executada nessa chamada.
        return self.request(messages,tools,cancel,None,prime=True)

    def request(self, messages, tools, cancel, callback, prime=False, *, response_format=None):
        body = dict(model=self.model, messages=messages, temperature=0, max_tokens=1 if prime else 512,
                    stream=callback is not None, chat_template_kwargs={"enable_thinking":False})
        if response_format is not None:
            if tools or prime: raise ValueError("Formato estruturado exige consulta isolada")
            body["response_format"]=response_format
        if callback is not None:
            body["stream_options"]={"include_usage":True}
        if tools:
            body.update(tools=tools, tool_choice="auto")
        headers = {"Content-Type":"application/json"}
        if self.key:
            headers["Authorization"] = "Bearer " + self.key
        conn = http.client.HTTPConnection(self.host, self.port, timeout=self.timeout)
        done = Event()
        deadline = monotonic() + self.timeout
        try:
            conn.connect()
            sock = conn.sock
            def watch():
                while not done.wait(.05):
                    if cancel.is_set() or monotonic() > deadline:
                        try:
                            sock.shutdown(socket.SHUT_RDWR)
                        except OSError:
                            pass
                        return
            Thread(target=watch, daemon=True).start()
            conn.request("POST", "/v1/chat/completions", json.dumps(body).encode(), headers)
            response = conn.getresponse()
            if response.status != 200:
                detail=response.read(2048).decode("utf-8","replace").replace("\n"," ")[:500]
                raise RuntimeError(f"HTTP local {response.status}: {detail}")
            if callback is not None:
                self.timings = {}
                return parse_stream(response, callback, self.timings)
            payload=json.loads(response.read(4_000_000))
            choice=payload["choices"][0]
            self.last_usage={**(payload.get("timings") or {}),**(payload.get("usage") or {})}
            if prime:
                return None
            msg = choice["message"]
            if not isinstance(msg, dict) or msg.get("role") != "assistant" or choice.get("finish_reason") == "length":
                raise ValueError("Resposta inválida ou truncada.")
            return msg
        finally:
            done.set()
            conn.close()


def parse_stream(response, callback, timings=None):
    content, calls, reason, size = [], {}, None, 0
    while True:
        line = response.readline(65537)
        size += len(line)
        if not line or len(line)>65536 or size>4_000_000:
            raise ValueError("Fluxo incompleto ou excessivo")
        if not line.startswith(b"data:"):
            continue
        data = line[5:].strip()
        if data == b"[DONE]":
            break
        chunk = json.loads(data)
        if timings is not None:
            timings.update(chunk.get("timings") or {})
            usage=chunk.get("usage") or {}
            if usage:
                timings.update({k:usage[k] for k in ("prompt_tokens","completion_tokens") if k in usage})
        if "error" in chunk:
            raise ValueError("Erro durante geração")
        if not chunk.get("choices"):
            continue
        choice = chunk["choices"][0]
        reason = choice.get("finish_reason") or reason
        part = choice.get("delta", {})
        if part.get("role","assistant") != "assistant":
            raise ValueError("Papel inválido")
        if part.get("content"):
            content.append(part["content"])
            callback(part["content"])
        for call in part.get("tool_calls", []):
            idx = call["index"]
            if type(idx) is not int or not 0 <= idx < 4:
                raise ValueError("Índice de ferramenta inválido")
            item = calls.setdefault(idx, {"id":"","type":"function","function":{"name":"","arguments":""}})
            item["id"] += call.get("id") or ""
            for key in ("arguments","name"):
                item["function"][key] += call.get("function",{}).get(key) or ""
    if reason not in ("stop","tool_calls") or (reason=="tool_calls" and not calls):
        raise ValueError("Geração truncada ou inválida.")
    result = {"role":"assistant","content":"".join(content)}
    if calls:
        result["tool_calls"] = [calls[k] for k in sorted(calls)]
    return result
