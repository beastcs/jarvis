import sounddevice as sd
import numpy as np
import threading
import time
from faster_whisper import WhisperModel
from config import SAMPLE_RATE, WAKE_PHRASES

# Use tiny model for wake detection — fast and low CPU
_wake_model = WhisperModel("tiny", compute_type="int8")

_triggered  = threading.Event()
_running    = threading.Event()
_running.set()

CHUNK_SECS  = 2.5   # listen in short bursts for wake phrase

def _normalize(text: str) -> str:
    return text.lower().strip().replace(",", "").replace(".", "").replace("!", "")

def _listen_chunk() -> str:
    audio = sd.rec(
        int(CHUNK_SECS * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32"
    )
    sd.wait()
    audio_np = audio.flatten()
    segments, _ = _wake_model.transcribe(audio_np, language="en")
    return " ".join(s.text for s in segments).strip()

def _watch_loop():
    print("👂 Wake word listener active — say 'Wake up daddy's home'")
    while _running.is_set():
        try:
            heard = _normalize(_listen_chunk())
            if any(phrase in heard for phrase in WAKE_PHRASES):
                print(f"\n🔔 Wake phrase detected: '{heard}'")
                _triggered.set()
                # Pause watching while Jarvis handles the session
                while _triggered.is_set() and _running.is_set():
                    time.sleep(0.5)
        except Exception as e:
            print(f"  [Wake listener error: {e}]")
            time.sleep(1)

def start():
    t = threading.Thread(target=_watch_loop, daemon=True)
    t.start()

def wait_for_wake():
    _triggered.wait()

def reset():
    _triggered.clear()

def stop():
    _running.clear()