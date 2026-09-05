# Jarvis — Project Blueprint
*College AI term project · 3-month deadline*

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

## Known Open Issues ⚠️
- [ ] **Mic feedback / garbled long-listens** — first test run showed suspiciously long "Listening..." bursts with garbled transcripts, likely the mic picking up Jarvis's own TTS output through speakers. Not yet deliberately re-tested. **Fix**: mute/pause input stream during `speak()`, or test on a headset to confirm the cause.
- [ ] Duplicate REMEMBER instruction paragraph in `llm.py` — harmless but should be cleaned up
- [ ] Briefing temperature (0.9) may still be too high for reliably factual delivery — worth a lower-temperature test pass
- [ ] No error handling yet for Ollama being unreachable, mic device not found, or other startup failures 

## Roadmap — Remaining ~2.5 Months

### Phase 1: Harden the core (finish this first)
- Fix mic feedback issue
- Add basic error handling (Ollama down, no mic, etc.) — matters for demo day reliability
- Clean up remaining prompt duplication

### Phase 2: Vision integration (the actual new project work)
- Pick and integrate a local vision-language model (candidates: Qwen2.5-VL 7B, or similar — TBD)
- Build the capture → describe → feed-into-brain pipeline
- Decide interaction model: **on-trigger** ("what do you see?") vs. **continuous** (always watching) — on-trigger is the safer scope for a 3-month deadline
- Wire vision output into existing memory system (should Jarvis remember what it saw?)
- Apply the same anti-hallucination lessons learned here — don't let the model invent what it "saw" when uncertain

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
