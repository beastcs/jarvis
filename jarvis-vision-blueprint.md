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
