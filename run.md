# Jarvis — How to Run & Test Checklist

Covers setup, face enrollment, running Jarvis, and verifying all core, vision, face recognition, and session-lifecycle features.

---

## 1. Prerequisites

### Project Structure

Make sure your project folder contains:

- Core modules: `main.py`, `config.py`, `llm.py`, `vision.py`, `stt.py`, `tts.py`, `wakeword.py`, `briefing.py`, `news.py`
- Memory package: `memory/__init__.py`, `memory/core.py`, `memory/episodic.py`, `memory/working.py`
- Face package: `face/__init__.py`, `face/faces.py`, `face/enroll.py`
- Auto-generated on first run: `models/` (YuNet + SFace ONNX files), `memory/core_memory.json`, `memory/episodic_memory.json`, `memory/faces.json`

### Ollama

Ensure Ollama is running and all three models are pulled:

```bash
ollama list
```
