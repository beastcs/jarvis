import edge_tts
import asyncio
import pygame
import tempfile
import os
import threading
from config import VOICE

_speak_lock = threading.Lock()

def speak(text: str):
    if not text.strip():
        return

    with _speak_lock:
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
        os.unlink(tmp_path)