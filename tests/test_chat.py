import io
import json
from threading import Event
import unittest
from unittest.mock import patch
from jarvis.engine import parse_stream
from jarvis.chat import summarize
from jarvis.tools import Registry
from jarvis.windows import Apps,Controls,Window


class ChatTests(unittest.TestCase):
    def test_usage_after_finish(self):
        chunks=[{"choices":[{"delta":{"content":"olá"},"finish_reason":"stop"}],
                 "timings":{"predicted_ms":44.5,"predicted_n":3}},
                {"choices":[],"usage":{"prompt_tokens":86,"completion_tokens":3}}]
        data=b"".join(b"data: "+json.dumps(r).encode()+b"\n" for r in chunks)+b"data: [DONE]\n"
        stats={}
        msg=parse_stream(io.BytesIO(data),lambda _:None,stats)
        self.assertEqual(msg["content"],"olá")
        self.assertEqual(stats["prompt_tokens"],86)
        self.assertEqual(stats["predicted_ms"],44.5)

    def test_multiple_generations(self):
        def sample(outputs,inputs,ms,rate):
            return dict(event="usage",inputs=inputs,outputs=outputs,decode_ms=ms,rate=rate,prompt_ms=10)
        data=summarize([sample(2,300,100,10),sample(6,321,200,25),
                        dict(event="first_delta",elapsed_ms=762),
                        dict(event="tool_end",ok=True,tool="read_text",args={"path":"privado"})])
        self.assertEqual((data["inputs"],data["outputs"],data["tokens_s"]),(621,8,20))
        self.assertEqual(data["first_text_ms"],762)
        self.assertNotIn("privado",str(data))

    def test_no_metric_for_cancelled(self):
        self.assertIsNone(summarize([])["tokens_s"])

    def test_no_launch_without_approval(self):
        apps=Apps(lambda _:False,Event())
        registry=Registry()
        apps.register(registry)
        apps.items={"editor":("C:/example.exe",None)}
        with patch("subprocess.Popen") as start:
            self.assertFalse(registry.invoke("activate_app",{"app":"editor"})["ok"])
            start.assert_not_called()
        self.assertTrue(registry.blocked)

    def test_missing_app_precondition(self):
        apps=Apps(lambda _:False,Event())
        registry=Registry()
        apps.register(registry)
        with patch.object(apps,"discover") as discover:
            result=registry.invoke("activate_app",{"app":"outro"})
            self.assertFalse(result["ok"])
            self.assertTrue(result["precondition"])
            self.assertFalse(registry.blocked)
            discover.assert_called_once()

    def test_stale_approval(self):
        cancel=Event()
        ui=Controls(Window(1,1,"Teste"),lambda _:False,cancel)
        ui.snapshot={"2":{"name":"Campo","action":"append","id":"2"}}
        with patch.object(ui,"_call") as worker:
            with self.assertRaises(PermissionError):
                ui.append("2","teste")
            with self.assertRaises(KeyError):
                ui.append("2","teste")
            worker.assert_not_called()

    def test_no_typed_command_or_wrong_field(self):
        ui=Controls(Window(1,1,"Teste"),lambda _:True,Event())
        ui.snapshot={"2":{"name":"Campo","action":"append","id":"2"},
                     "3":{"name":"Botão","action":"toggle","id":"3"}}
        for i,text in [("2","a\0b"),("2",""),("2","c"*801),("3","ok")]:
            with self.assertRaises(ValueError):
                ui.append(i,text)

    def test_selection_is_single_use(self):
        ui=Controls(Window(1,1,"Teste"),lambda _:True,Event())
        ui.snapshot={"2":{"name":"Campo","action":"append","id":"2"}}
        with patch.object(ui,"_call",return_value={"verified":True}) as worker:
            self.assertTrue(ui.append("2","texto")["verified"])
            self.assertFalse(ui.snapshot)
            worker.assert_called_once()
