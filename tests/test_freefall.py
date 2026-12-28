import json
import subprocess
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from jarvis.tools import freefall_inspect_screen, _ensure_ollama, _stop_owned_ollama


class FreefallIntegration(unittest.TestCase):
    def test_experimental_observer_is_never_an_agent_tool(self):
        from jarvis.tools import build_registry
        from jarvis.server import STATE
        from jarvis.memory import Memory
        mem=Memory(":memory:")
        try:
            with patch.object(Path,"is_file",return_value=True):
                reg=build_registry(STATE/"workspace",mem)
            self.assertNotIn("freefall_inspect_screen",reg.entries)
        finally:
            mem.close()

    def test_screen_inspection_uses_local_read_only_observer(self):
        evidence={"mode":"observe-only","injection":False,"provider":"ollama:qwen3.5:0.8b",
                  "capture":{"sent":[960,540]},"timing":{"total_s":12.3},"answer":"Tela de teste visível."}
        completed=subprocess.CompletedProcess(args=[],returncode=0,stdout=json.dumps(evidence),stderr='')
        with patch.object(Path,'is_file',return_value=True), patch(
            'jarvis.tools._ensure_ollama',return_value=None), patch(
            'jarvis.tools.subprocess.run',return_value=completed) as run:
            result=freefall_inspect_screen('Descreva a janela atual.')
        command=run.call_args.args[0]
        self.assertIn('freefall_observe.py',command[1])
        self.assertIn('--task',command)
        self.assertIn('Descreva a janela atual.',command)
        self.assertIn('qwen3.5:0.8b',command)
        self.assertNotIn('--live',command)
        self.assertEqual(run.call_args.kwargs['timeout'],150)
        self.assertFalse(result['injection'])
        self.assertEqual(result['mode'],'observe-only')
        self.assertIn('Tela de teste visível',result['answer'])

    def test_selects_the_2b_visual_model_when_requested(self):
        evidence={"mode":"observe-only","injection":False,"provider":"ollama:qwen3.5:2b","answer":"Chrome"}
        completed=subprocess.CompletedProcess(args=[],returncode=0,stdout=json.dumps(evidence),stderr='')
        with patch.object(Path,'is_file',return_value=True), patch(
            'jarvis.tools._ensure_ollama',return_value=None), patch(
            'jarvis.tools.subprocess.run',return_value=completed) as run:
            result=freefall_inspect_screen('Identifique o aplicativo.','qwen3.5:2b')
        self.assertIn('qwen3.5:2b',run.call_args.args[0])
        self.assertEqual(result['provider'],'ollama:qwen3.5:2b')

    def test_rejects_unapproved_models(self):
        with self.assertRaises(ValueError):
            freefall_inspect_screen('Observe a tela.','qwen3.5:4b')

    def test_nonzero_exit_is_not_reported_as_success(self):
        completed=subprocess.CompletedProcess(args=[],returncode=2,stdout='',stderr='provider unavailable')
        with patch.object(Path,'is_file',return_value=True), patch(
            'jarvis.tools._ensure_ollama',return_value=None), patch(
            'jarvis.tools.subprocess.run',return_value=completed):
            with self.assertRaisesRegex(RuntimeError,'provider unavailable'):
                freefall_inspect_screen('Observe a tela.')

    def test_timeout_is_not_retried_or_reported_as_success(self):
        with patch.object(Path,'is_file',return_value=True), patch(
            'jarvis.tools._ensure_ollama',return_value=None), patch(
            'jarvis.tools.subprocess.run',side_effect=subprocess.TimeoutExpired('freefall',150)):
            with self.assertRaisesRegex(RuntimeError,'150 segundos'):
                freefall_inspect_screen('Observe a tela.')

    def test_malformed_or_actionable_response_is_rejected(self):
        for output in ('not-json',json.dumps({'mode':'live','injection':True,'answer':'done'})):
            completed=subprocess.CompletedProcess(args=[],returncode=0,stdout=output,stderr='')
            with patch.object(Path,'is_file',return_value=True), patch(
                'jarvis.tools._ensure_ollama',return_value=None), patch(
                'jarvis.tools.subprocess.run',return_value=completed):
                with self.subTest(output=output), self.assertRaises(RuntimeError):
                    freefall_inspect_screen('Observe a tela.')

    def test_existing_ollama_server_is_reused(self):
        with patch('jarvis.tools._ollama_ready',return_value=True), patch(
            'jarvis.tools.subprocess.Popen') as start:
            self.assertIsNone(_ensure_ollama())
        start.assert_not_called()

    def test_ollama_is_started_only_when_absent_and_can_be_stopped(self):
        proc=Mock()
        proc.poll.return_value=None
        with patch('jarvis.tools._ollama_ready',side_effect=[False,True]), patch(
            'jarvis.tools.shutil.which',return_value='ollama.exe'), patch(
            'jarvis.tools.subprocess.Popen',return_value=proc) as start:
            owned=_ensure_ollama()
        self.assertIs(owned,proc)
        self.assertIn('OLLAMA_MAX_LOADED_MODELS',start.call_args.kwargs['env'])
        _stop_owned_ollama(owned)
        proc.terminate.assert_called_once()
        proc.wait.assert_called_once_with(timeout=5)

    def test_invalid_instructions_are_rejected(self):
        for task in ('', '   ', 'x'*801, None):
            with self.subTest(task=repr(task)), self.assertRaises(ValueError):
                freefall_inspect_screen(task)


if __name__=='__main__':
    unittest.main()
