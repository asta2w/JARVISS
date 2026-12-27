"""SAPI do Windows. Texto entra via stdin, nunca interpolado como código."""
import subprocess
from .server import PS, HIDDEN

SYNTH = r"""
$ErrorActionPreference="Stop"
Add-Type -AssemblyName System.Speech
$s=New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $v=$s.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -eq "pt-BR" } | Select-Object -First 1
    if(!$v){throw "Voz pt-BR ausente"}
    $s.SelectVoice($v.VoiceInfo.Name)
    $text=(New-Object IO.StreamReader([Console]::OpenStandardInput(),[Text.Encoding]::UTF8)).ReadToEnd()
    $s.Speak($text)
} finally { $s.Dispose() }
"""


class Voice:
    def __init__(self):
        self.proc = None

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            self.proc.wait(timeout=3)
        self.proc = None

    def speak(self, text, test=False):
        self.stop()
        cmd = SYNTH
        if test:
            cmd = cmd.replace("$s.Speak($text)", """
            $m=New-Object IO.MemoryStream
            $fmt=New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000,[System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,[System.Speech.AudioFormat.AudioChannel]::Mono)
            $s.SetOutputToAudioStream($m,$fmt)
            $s.Speak($text)
            $s.SetOutputToNull()
            if($m.Length -lt 512){throw 'Sem áudio'}
            [Console]::OpenStandardOutput().Write($m.ToArray(),0,$m.Length)
            """)
        self.proc = subprocess.Popen([PS,"-NoProfile","-NonInteractive","-Command",cmd],
                                     creationflags=HIDDEN, stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE if test else subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL)
        data = text[:1500].encode()
        if test:
            out,_ = self.proc.communicate(data, timeout=10)
            return out
        try:
            self.proc.stdin.write(data)
            self.proc.stdin.close()
        except BrokenPipeError:
            self.stop()
            raise RuntimeError("Voz pt-BR indisponível")
