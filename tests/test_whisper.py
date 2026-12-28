import io
import json
import unittest
import wave
from threading import Event
from unittest.mock import Mock, patch

from jarvis.listen import WhisperService


class WhisperLocal(unittest.TestCase):
    def test_wav_is_pcm16_mono_16khz(self):
        pcm=b"\x01\x00"*1600
        raw=WhisperService._wav(pcm)
        with wave.open(io.BytesIO(raw),"rb") as audio:
            self.assertEqual(audio.getnchannels(),1)
            self.assertEqual(audio.getsampwidth(),2)
            self.assertEqual(audio.getframerate(),16000)
            self.assertEqual(audio.readframes(audio.getnframes()),pcm)

    def test_local_multipart_request_returns_text(self):
        service=WhisperService()
        service.path="/jarvis-asr-test"
        service.port=12345
        response=Mock(status=200)
        response.read.return_value=json.dumps({"text":"Olá, irmão. Tudo certo?"}).encode()
        conn=Mock()
        conn.getresponse.return_value=response
        with patch.object(service,"_start",return_value=True), patch("jarvis.listen.http.client.HTTPConnection",return_value=conn):
            result=service.transcribe(b"\x00\x00"*1600)
        self.assertEqual(result,"Olá, irmão. Tudo certo?")
        args,kwargs=conn.request.call_args
        self.assertEqual(args[0],"POST")
        self.assertEqual(args[1],service.path)
        self.assertIn(b'name="language"',kwargs["body"])
        self.assertIn(b"pt",kwargs["body"])
        self.assertIn(b'filename="audio.wav"',kwargs["body"])
        self.assertIn(b"audio/wav",kwargs["body"])
        conn.close.assert_called_once()

    def test_missing_model_falls_back_without_starting_process(self):
        service=WhisperService()
        service.port=0
        service.binary=service.root/"missing-whisper-server.exe"
        service.model=service.root/"missing-model.bin"
        self.assertFalse(service._start())
        self.assertIn("não instalado",service.last_error)
        self.assertIsNone(service.proc)

    def test_http_error_is_reported_as_fallback(self):
        service=WhisperService()
        response=Mock(status=503)
        response.read.return_value=b"service unavailable"
        conn=Mock()
        conn.getresponse.return_value=response
        with patch.object(service,"_start",return_value=True), patch("jarvis.listen.http.client.HTTPConnection",return_value=conn):
            self.assertIsNone(service.transcribe(b"\x00\x00"*100))
        self.assertIn("503",service.last_error)
        conn.close.assert_called_once()

    def test_only_accepts_a_verified_whisper_server(self):
        service=WhisperService()
        service.proc=Mock()
        service.proc.poll.return_value=None
        service.port=51317
        response=Mock(status=200)
        response.read.return_value=b'<title>Whisper.cpp Server</title>'
        conn=Mock()
        conn.getresponse.return_value=response
        with patch('jarvis.listen.http.client.HTTPConnection',return_value=conn):
            self.assertTrue(service._ready())
        self.assertTrue(service.verified)
        conn.close.assert_called_once()

    def test_rejects_an_unrelated_local_http_service(self):
        service=WhisperService()
        service.proc=Mock()
        service.proc.poll.return_value=None
        service.port=51317
        response=Mock(status=200)
        response.read.return_value=b'<title>Unrelated local server</title>'
        conn=Mock()
        conn.getresponse.return_value=response
        with patch('jarvis.listen.http.client.HTTPConnection',return_value=conn):
            self.assertFalse(service._ready())
        self.assertFalse(service.verified)
        conn.close.assert_called_once()

    def test_never_adopts_an_external_service(self):
        service=WhisperService()
        service.port=8178
        with patch("jarvis.listen.http.client.HTTPConnection") as conn:
            self.assertFalse(service._ready())
            conn.assert_not_called()

    def test_cancelled_audio_is_not_sent(self):
        service=WhisperService()
        stop=Event(); stop.set()
        with patch.object(service,"_start") as start, patch("jarvis.listen.http.client.HTTPConnection") as conn:
            self.assertIsNone(service.transcribe(b"\x00\x00"*1600,stop))
            start.assert_not_called()
            conn.assert_not_called()

    def test_bounded_pcm(self):
        service=WhisperService()
        with patch.object(service,"_start") as start:
            for pcm in (b"",b"\x01",b"\x00"*(32000*21)):
                self.assertIsNone(service.transcribe(pcm))
            start.assert_not_called()

    def test_idle_reaper_does_not_stop_a_newer_session(self):
        service=WhisperService()
        service.last_used=2
        with patch.object(service,"close") as close:
            service._reap(1)
            close.assert_not_called()
            service._reap(2)
            close.assert_called_once()

    def test_close_only_terminates_owned_process(self):
        service=WhisperService()
        proc=Mock()
        proc.poll.return_value=None
        service.proc=proc
        service.close()
        proc.terminate.assert_called_once()
        proc.wait.assert_called_once_with(timeout=3)
        self.assertIsNone(service.proc)


if __name__=="__main__":
    unittest.main()
