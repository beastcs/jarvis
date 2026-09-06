import sounddevice as sd
import numpy as np
import webrtcvad
import collections
from faster_whisper import WhisperModel
from config import WHISPER_MODEL, SAMPLE_RATE, VAD_AGGRESSIVENESS, SILENCE_THRESHOLD, MAX_RECORD_SECS

# Load once at startup
_model = WhisperModel(WHISPER_MODEL, compute_type="int8")
_vad   = webrtcvad.Vad(VAD_AGGRESSIVENESS)

FRAME_MS      = 30                          # VAD frame size in ms
FRAME_SAMPLES = int(SAMPLE_RATE * FRAME_MS / 1000)
FRAME_BYTES   = FRAME_SAMPLES * 2           # 16-bit PCM = 2 bytes/sample
SILENCE_FRAMES = int(SILENCE_THRESHOLD * 1000 / FRAME_MS)

def listen() -> str:
    print("\n🎤 Listening...", end="", flush=True)

    frames      = []
    silent_run  = 0
    has_speech  = False
    total_frames = 0
    max_frames  = int(MAX_RECORD_SECS * 1000 / FRAME_MS)
    try:
        with sd.RawInputStream(
            samplerate=SAMPLE_RATE,
            blocksize=FRAME_SAMPLES,
            dtype="int16",
            channels=1
        ) as stream:
            while total_frames < max_frames:
                raw, _ = stream.read(FRAME_SAMPLES)
                frame  = bytes(raw)
                frames.append(frame)
                total_frames += 1

                is_speech = _vad.is_speech(frame, SAMPLE_RATE)

                if is_speech:
                    has_speech = True
                    silent_run = 0
                    print(".", end="", flush=True)
                else:
                    if has_speech:
                        silent_run += 1
                        if silent_run >= SILENCE_FRAMES:
                            break   # Natural end of speech detected

        if not has_speech:
            return ""

        # Convert raw PCM → float32 numpy array for Whisper
        audio_bytes = b"".join(frames)
        audio_np    = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0

        segments, _ = _model.transcribe(audio_np, language="en")
        text = " ".join(s.text for s in segments).strip()

        if text:
            print(f"\n  You: {text}")
        return text
    except sd.PortAudioError:
        print("  [⚠️ Microphone not found or unavailable]")
        return ""