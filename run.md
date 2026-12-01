# Jarvis — How to Run + Test Checklist

Covers: running Jarvis, and verifying the vision-thread fix in `main.py`
(one background watcher per session, stopped when the session ends).

---

## 1. Before you run

### Files

- Replace your project's `main.py` with the fixed one.
- Keep everything else as is (`config.py`, `llm.py`, `vision.py`, `tts.py`, `stt.py`, `wakeword.py`, `briefing.py`, `news.py`, and the `memory/` package + folder).

### Ollama

Make sure Ollama is running and the three models are pulled:

```
ollama list
```

You should see:

- `llama3.1:8b`
- `nomic-embed-text`
- `qwen2.5vl:7b`

If one is missing:

```
ollama pull llama3.1:8b
ollama pull nomic-embed-text
ollama pull qwen2.5vl:7b
```

### Python packages

From your project's virtual environment:

```
pip install requests sounddevice numpy webrtcvad faster-whisper edge-tts pygame opencv-python
```

Note: on Windows, `webrtcvad` sometimes fails to build. If so, use `pip install webrtcvad-wheels` instead.

### Hardware

- Microphone connected (headphones are fine)
- Webcam connected and not in use by another app (Zoom, Teams, browser tab)
- Good, steady lighting (flicker triggers false "changes")

---

## 2. Run it

From the project folder:

```
python main.py
```

You should see the banner, then:

```
👂 Wake word listener active — say 'Wake up daddy's home'
```

### Voice commands cheat sheet

| What you want    | Say                                                                   |
| ---------------- | --------------------------------------------------------------------- |
| Wake Jarvis      | "wake up", "daddy's home", or "hey jarvis"                            |
| Ask what he sees | "what do you see", "look at this", "what am I holding", "take a look" |
| Put him to sleep | "go to sleep", "sleep", "goodbye", "shut down"                        |
| Quit the program | "exit", "quit", or "terminate"                                        |
| Auto-sleep       | Stay silent for 3 listening rounds                                    |

You can also stop with `Ctrl+C`.

### Console messages to know

| Message                     | Meaning                                  |
| --------------------------- | ---------------------------------------- |
| `🔔 Wake phrase detected`   | Wake word heard, session starting        |
| `⚡ Generating briefing...` | Briefing being built                     |
| `🎤 Listening...`           | Waiting for you to speak                 |
| `👁️  Looking...`            | Trigger-phrase vision call               |
| `👁️  Change detected...`    | Background watcher saw a scene change    |
| `Jarvis (proactive): ...`   | Unprompted vision comment (spoken aloud) |

---

## 3. Test checklist — vision-thread fix

**What was wrong:** every wake started a new background watcher and nothing stopped the old one. After the 2nd wake there were 2 watchers, and they kept commenting while Jarvis was "asleep".

**What to prove:** one watcher per session, and silence after the session ends.

### Optional: objective proof with a thread counter

Temporarily add this as the first line inside `_converse()` in `main.py`:

```python
print(f"[debug] active threads: {threading.active_count()}")
```

Remove it after testing.

### Tests

Tick each box as you go.

#### Pre-flight

- [ ] Ollama running, 3 models present
- [ ] Camera works (run one trigger test in T1 to confirm)
- [ ] `python main.py` starts with no import errors

#### T1 — Normal session still works

- [ ] Say "wake up" → briefing is generated and spoken
- [ ] `[debug] active threads` printed (note the number: **\_\_** )
- [ ] Say "what do you see" → Jarvis describes the scene aloud
- [ ] Say something normal ("what time is it") → get a spoken answer

#### T2 — Proactive comments work during a session

- [ ] Stay still for ~10 seconds (let the baseline frame settle)
- [ ] Walk into frame / move an object / wave
- [ ] Within ~5–10 seconds: `Change detected...` then `Jarvis (proactive): ...` and it is spoken
- [ ] Move again right away (inside 15 seconds) → no second comment (cooldown working)

#### T3 — Silence after "go to sleep" (the key test)

- [ ] Say "go to sleep" → Jarvis says goodbye line
- [ ] Wait ~10 seconds (lets any in-flight vision call finish)
- [ ] Now move around in front of the camera for ~30 seconds
- [ ] **PASS:** no `Jarvis (proactive):` lines and no speech
- [ ] (A single `Change detected...` line right at the moment of sleep is acceptable; spoken output is not)

#### T4 — Second wake has exactly one watcher

- [ ] Say "wake up" again → briefing plays
- [ ] `[debug] active threads` is the **same number** as T1 (not +1)
- [ ] Move something → exactly **one** proactive comment per change, never two overlapping voices
- [ ] Console never shows two `Change detected...` lines within the same few seconds

#### T5 — Repeat the cycle

- [ ] Sleep → wake → sleep → wake (3 cycles total)
- [ ] Thread count stays the same every wake
- [ ] No overlapping speech, no cut-off sentences

#### T6 — Idle timeout path

- [ ] Wake Jarvis, then stay silent
- [ ] After 3 empty listens he says "Going back to sleep..."
- [ ] Wait 10 seconds, then move in front of the camera → silence

#### T7 — Clean exit

- [ ] Wake Jarvis, say "terminate"
- [ ] He says "Shutting down completely. Goodbye."
- [ ] Program exits back to the terminal (no hang)

### Pass criteria

All of T3, T4, T5, T6 must pass. T1, T2, T7 are regression checks (they should behave exactly as before).

---

## 4. Known behavior that is NOT this bug

- **A false "change" right after re-waking.** The last camera frame from the previous session is still stored in `vision.py`, so the first comparison in a new session can fire immediately. This is a separate small fix (reset the stored frame at session start).
- **False triggers from lighting flicker or small movement.** Change-detection tuning is deliberately deferred.
- **Vague object descriptions / wrong colors in low light.** Also deferred.

---

## 5. If something fails

Write down:

1. Which test (T3, T4, ...) and which step
2. The console lines around it (copy/paste)
3. The `[debug] active threads` numbers per wake

Send those back and we can pin down the cause.

---

## 6. After this passes

Next up: **item 3 — wire vision output into memory** (proactive comments into `session_log`, behind a lock).
