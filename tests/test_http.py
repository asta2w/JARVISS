"""Exercita transporte HTTP real em loopback, com servidor de teste (não é LLM)."""
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from jarvis.engine import LocalEngine

class Handler(BaseHTTPRequestHandler):
    received=None
    def log_message(self,*args): pass
    def do_POST(self):
        Handler.received=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path!="/v1/chat/completions":
            self.send_error(404); return
        data=json.dumps({"choices":[{"message":{"role":"assistant","content":"ok"}}]}).encode()
        self.send_response(200); self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)

class HTTPTests(unittest.TestCase):
    def test_loopback_contract(self):
        server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
        try:
            engine=LocalEngine(f"http://127.0.0.1:{server.server_port}","fixture")
            result=engine.complete([{"role":"user","content":"olá"}],[])
            self.assertEqual(result["content"],"ok")
            self.assertEqual(Handler.received["model"],"fixture")
            self.assertFalse(Handler.received["stream"])
        finally:
            server.shutdown(); server.server_close(); thread.join()
