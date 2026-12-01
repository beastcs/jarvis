# Jarvis — Project Blueprint

_College AI term project · Local Multimodal Voice Assistant_

## Current Stack

- **Brain & Router**: Python + Ollama (`llama3.1:8b`) — handles conversation, memory directives (`REMEMBER:`), and trigger-free routing (`USE_VISION`, `USE_FACE`)
- **Vision**: Ollama (`qwen2.5vl:7b`) — on-demand high-resolution (1280x720) object, scene, and screen/text explanation, plus optional background frame-differencing mode
- **Face Recognition**: OpenCV YuNet (`face_detection_yunet_2023mar.onnx`) + SFace (`face_recognition_sface_2021dec.onnx`) in `face/` — local CPU inference with cosine-similarity matching (`memory/faces.json`)
- **STT**: `faster-whisper` (`base` model for conversation, `tiny` for wake-word detection) + `webrtcvad`
- **TTS**: `edge-tts` (`en-GB-RyanNeural`) wrapped in error handling with optional offline `pyttsx3` fallback
- **Wake word**: Continuous background listener (`wakeword.py`), phrases: `"wake up"`, `"daddy's home"`, `"hey jarvis"`
- **Memory**: Three-tier — working (sliding window, 12 turns, including wake-up briefing), episodic (`nomic-embed-text` embeddings + cosine similarity recall), and persistent core facts (`memory/core_memory.json`)
- **Extras**: Smart wake-up briefing (time/date, weather via `wttr.in`, random fact, personalized via core memory) and live BBC RSS news headlines
- **Hardware**: Ryzen 5 9600X, 32GB RAM, RX 9060 XT 16GB, DeepCool PL650D 650W PSU
- **Frontend (deferred)**: Unity 3D avatar (UniVRM, uLipSync, NativeWebSocket) — listed as future work

---

## Roadmap & Status

### Phase 1: Harden the core — COMPLETE

- [x] Full voice loop working end-to-end: wake word -> briefing -> listen -> respond -> speak -> sleep
- [x] Core memory persists explicit user facts across sessions (`REMEMBER:` directive tightened to prevent hallucinated facts)
- [x] Episodic memory stores and recalls session summaries via `nomic-embed-text` embeddings
- [x] Real news integration (BBC RSS) with code-level fallback on network failure
- [x] Anti-hallucination system prompt — refuses to fabricate news, live data, or visual observations
- [x] Real-time time/date injected into every LLM prompt
- [x] Mic long-listen bug resolved (`VAD_AGGRESSIVENESS = 3`)
- [x] Wake-up briefing added to `WorkingMemory` so follow-up questions work immediately after wake
- [x] Error handling: Ollama-unreachable fallback, mic-unavailable fallback, briefing-failure fallback, and `edge-tts` 403 crash protection (`try/except` + `pyttsx3` fallback in `tts.py`)

### Phase 2: Vision & Face Recognition Integration — COMPLETE

**Interaction mode: Trigger-free LLM-routed On-Demand (default) + Optional Proactive Mode**

- By default (`PROACTIVE_VISION = False` in `config.py`), the camera only activates when the user asks a visual or identity question—no background snapshots or unprompted interruptions.
- Instead of brittle keyword lists, `llama3.1:8b` routes natural speech by emitting `USE_VISION` or `USE_FACE` directives.
- Optional proactive background mode (`PROACTIVE_VISION = True`) remains available: a 5-second grayscale frame-differencing loop with a 15-second cooldown and a `threading.Event` stop flag so background threads exit cleanly on sleep/timeout/terminate.

**Built and verified live:**

- [x] `vision.py`: `capture_frame(hires=...)`, `describe_scene()`, `ask_about_scene(question)`, `has_scene_changed()`
- [x] High-res capture (1280x720 with 8 warm-up frames) for reading/explaining text on screens and identifying held objects
- [x] Vision anti-hallucination prompt (`QUESTION_PROMPT`) instructing `qwen2.5vl:7b` to state when something is blurry, cut off, or unreadable instead of guessing
- [x] `face/faces.py` & `face/enroll.py`: OpenCV YuNet + SFace local face detection, 5-frame averaged enrollment, and cosine-similarity recognition (threshold `0.363`) — verified live (`0.654` enrollment check, `0.729` in-session match)
- [x] Thread safety: `_camera_lock` in `vision.py`, `_speak_lock` in `tts.py`, and per-session `stop_vision` event in `main.py`
- [x] Memory integration: Vision and face recognition responses are logged into both `WorkingMemory` and `session_log` (saved to episodic memory when a session ends)

### Phase 3: Latency & Performance Evaluation — IN PROGRESS

Built-in `time.perf_counter()` instrumentation added to `main.py`. Initial live measurements:

| Pipeline Path     | Model / Stack              | Measured Latency                  | Notes                                                               |
| :---------------- | :------------------------- | :-------------------------------- | :------------------------------------------------------------------ |
| Standard LLM Turn | `llama3.1:8b` (Ollama)     | 4.97s – 6.04s                     | Includes episodic recall + generation                               |
| Face Recognition  | OpenCV YuNet + SFace (CPU) | 4.44s (in-session) / 5.89s (cold) | Dominated by webcam open + warm-up frames                           |
| On-Demand Vision  | `qwen2.5vl:7b` (1280x720)  | 28.36s (cold load)                | Includes VRAM model load alongside `llama3.1:8b` + 8 warm-up frames |

### Phase 4: Polish + Submission — IN PROGRESS

- [x] Update project blueprint (`jarvis-vision-blueprint.md`) and run/test guide (`run.md`)
- [ ] Finalize submission documentation (`DOCUMENTATION.md`: architecture diagram, design decisions, latency analysis, lessons learned)
- [ ] Write and rehearse live demo script (`DEMO_SCRIPT.md`)

---

## Deliberately Deferred / Future Work

- **Persistent camera handle**: Opening `cv2.VideoCapture` fresh per call adds ~3–4s of overhead; keeping the stream open in a background worker would cut face-recognition latency under 200ms.
- **Model preloading / keep-alive tuning**: Keeping `qwen2.5vl:7b` warm in VRAM or switching to a smaller VLM for quick queries to eliminate the ~28s cold-load spike.
- **Proactive change-detection tuning**: Filtering lighting flicker and minor motion when `PROACTIVE_VISION = True`.
- **Unity 3D Avatar**: UniVRM + uLipSync + NativeWebSocket frontend (partially set up, deferred from submission).
- **Standalone packaging**: Bundling local models, runtime, and license-checked weights into an offline desktop installe

# Jarvis — Project Blueprint

_College AI term project · 3-month deadline_

## Current Stack

- **Brain**: Python + Ollama (`llama3.1:8b`)
- **STT**: faster-whisper (`base` model for conversation, `tiny` for wake-word detection)
- **TTS**: edge-tts (`en-GB-RyanNeural`)
- **Wake word**: VAD-based, phrases: "wake up", "daddy's home", "hey jarvis"
- **Memory**: three-tier — working (sliding window, 12 turns), episodic (nomic-embed-text embeddings + cosine similarity recall), persistent core facts (JSON)
- **Extras**: smart wake-up briefing (time/date, weather via wttr.in, random fact, personalized via core memory)
- **Hardware**: Ryzen 5 9600X, 32GB RAM, RX 9060 XT 16GB, DeepCool PL650D 650W PSU
- **Frontend (parked)**: Unity 3D avatar (UniVRM, uLipSync, NativeWebSocket) — setup started, VRM import incomplete, intentionally deferred

## What's Done ✅

- [x] Full voice loop working end-to-end: wake word → briefing → listen → respond → speak → sleep
- [x] Core memory persists facts across sessions correctly
- [x] Episodic memory stores and recalls session summaries via embeddings
- [x] Real news integration (BBC RSS) — no more fabricated headlines
- [x] Anti-hallucination system prompt — refuses to guess at data it doesn't have
- [x] Real-time time/date injected directly into every prompt (not just the briefing) — closes a gap where the model would invent a time
- [x] REMEMBER directive tightened to stop the model from writing hallucinated content into permanent memory (this was a real bug — a fabricated Tesla headline got saved as a "fact" and kept poisoning future prompts until manually purged)
- [x] Code-level fallback for failed news fetch (returns a clean error message instead of letting the LLM improvise)

## Known Issues — All Resolved ✅

- [x] **Mic long-listens** — root cause was VAD picking up background noise (headphones ruled out speaker feedback). Fixed by raising `VAD_AGGRESSIVENESS` to 3.
- [x] Duplicate REMEMBER instruction paragraph in `llm.py` — cleaned up
- [x] Briefing temperature lowered to 0.5 for more reliably factual delivery
- [x] Error handling added: Ollama-unreachable fallback, mic-unavailable fallback, corrupted-JSON self-healing in `episodic.py`, briefing-failure fallback in `main.py`
- [x] Memory-poisoning fixed at the storage layer — `add_fact()` now rejects empty/garbage values (caught two real instances in testing: a fabricated Tesla headline saved as a "fact", and a literal "None" string saved as a fact)

## Roadmap — Remaining ~2.5 Months

### Phase 1: Harden the core — ✅ COMPLETE

All items above resolved and verified via live test runs.

### Phase 2: Vision integration (the actual new project work) — IN PROGRESS

**Interaction mode: LOCKED — Hybrid approach**

- A lightweight, cheap background check (frame differencing) runs on a 5-second poll to detect meaningful scene changes — computationally trivial, not a full VLM call
- When flagged, Jarvis reacts proactively without waiting for a trigger phrase
- The full VLM only runs on: (1) explicit trigger phrase, or (2) a flagged change
- 15-second cooldown between proactive comments to reduce spam

**Vision model: LOCKED — Qwen2.5-VL 7B** via Ollama (`ollama pull qwen2.5vl:7b`). ~5-6GB VRAM, native Ollama support, strong object grounding and screen/document reading.

**Face recognition**: not yet built. Will use a separate dedicated library (`face_recognition`/dlib or InsightFace) as part of the cheap background layer — not the VLM's job.

**Built and working so far:**

- [x] `vision.py`: `capture_frame()`, `describe_scene()`, `has_scene_changed()` — camera capture, VLM description, cheap frame-diff change detection
- [x] On-trigger vision wired into `main.py` ("what do you see", "what am I holding", etc.) — tested live, object grounding confirmed working (correctly identified a held object)
- [x] Background change-detection thread wired into `run_session()` — tested live, proactive comments confirmed firing on real changes
- [x] Camera thread-safety — added a lock around `capture_frame()` so the background thread and trigger-phrase calls can't collide on the webcam
- [x] TTS thread-safety — added a lock around `speak()` after discovering concurrent calls (background vision thread + main thread both talking) crashed pygame's audio device and cut off speech mid-sentence

**Still to do in Phase 2:**

- [ ] Face recognition (who is this?) — separate library, part of the cheap background layer
- [ ] Wire vision output into memory system — should Jarvis remember what it saw across a session or between wake cycles?
- [ ] Apply Phase-1-style anti-hallucination discipline to vision specifically — make sure it says "can't tell clearly" instead of confidently guessing when uncertain

## Deliberately Deferred — Accuracy/Polish (NOT doing yet, revisit after core features work)

Explicit call made: get features working end-to-end first, tune accuracy later as post-MVP updates.

- Vague/inconsistent object identification (e.g. described the same object as "red" then correctly, or gave generic "controller-like object" instead of a specific name) — acceptable for now, can improve via better prompting or a follow-up "look closer" pass later
- Color misperception in low light — lighting fixes and/or prompt tuning later
- Change-detection is currently noisy (fires on lighting flicker, minor movement) — threshold/logic tuning deferred
- Camera reopened fresh on every capture rather than kept persistently open — fine at current 5s poll rate, revisit only if faster polling is needed later
- Proactive vision comments can still land awkwardly mid-conversation (lock stops crashes/cutoffs, but doesn't yet time comments politely) — acceptable rough edge for now

### Phase 3: Real-time optimization

- Latency tuning: frame sampling rate, prompt size, possibly a smaller/faster VLM if needed
- Test under actual "real-time" conditions, not just single-shot queries

### Phase 4: Polish + submission

- Demo script — decide exactly what you'll show live
- Documentation: architecture diagram, design decisions, what you'd do differently
- Unity avatar: **not required for submission** — mention as future work since it's already partially built
- Buffer week for last-minute bugs

## Long-Term (post-submission)

- Product goal: sell as an offline, fully-local app — no API dependency
- Plan: keep the full-featured version for personal use; build a lighter/stripped-down variant (smaller quantized models, fewer features) so it runs on lower-spec end-user hardware
- Will need to check model licenses (Qwen, Llama, Gemma, etc.) for commercial redistribution before shipping
- Packaging (bundling model weights + runtime into an installer) is a separate, real chunk of work — budget time for it later
