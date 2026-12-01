# ─────────────────────────────────────────
#  Jarvis Configuration
# ─────────────────────────────────────────

OLLAMA_BASE     = "http://localhost:11434"
OLLAMA_MODEL    = "llama3.1:8b"
EMBED_MODEL     = "nomic-embed-text"

# STT
WHISPER_MODEL   = "base"        # tiny | base | small
SAMPLE_RATE     = 16000

# TTS
VOICE           = "en-GB-RyanNeural"   # Most Jarvis-like voice

# Memory
WORKING_TURNS   = 12            # How many turns to keep in active context
EPISODIC_LIMIT  = 5             # Max past episodes to inject per query
CORE_FILE       = "memory/core_memory.json"
EPISODIC_FILE   = "memory/episodic_memory.json"

# VAD (Voice Activity Detection)
VAD_AGGRESSIVENESS = 3          # 0-3, higher = more aggressive silence cutting
SILENCE_THRESHOLD  = 1.2        # seconds of silence before stopping recording
MAX_RECORD_SECS    = 30         # safety cap

#Wake word
CITY              = "Lucknow"   # for weather in briefing
WAKE_PHRASES    = ["wake up", "daddy's home", "hey jarvis"]

# Vision
VISION_MODEL   = "qwen2.5vl:7b"
CAMERA_INDEX   = 0          # 0 = default webcam, change if you have multiple
PROACTIVE_VISION = False    # True = background polling, False = on-demand only