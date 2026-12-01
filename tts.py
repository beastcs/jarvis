import edge_tts
import asyncio
import pygame
import tempfile
import os
import threading
from config import VOICE

_speak_lock = threading.Lock()

def _fallback_speak(text: str):
    try:
        import pyttsx3
        engine = pyttsx3.init()
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        print(f"  [⚠️ Offline TTS fallback unavailable: {e}]")

def speak(text: str):
    if not text.strip():
        return

    with _speak_lock:
        tmp_path = None
        try:
            async def _generate():
                communicate = edge_tts.Communicate(text, VOICE)
                with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as f:
                    tmp = f.name
                await communicate.save(tmp)
                return tmp

            tmp_path = asyncio.run(_generate())

            pygame.mixer.init()
            pygame.mixer.music.load(tmp_path)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)
            pygame.mixer.quit()
        except Exception as e:
            print(f"  [⚠️ Edge-TTS error: {e} — using fallback]")
            _fallback_speak(text)
        finally:
            if tmp_path and os.path.exists(tmp_path):
                os.unlink(tmp_path)