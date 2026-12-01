import sys
import threading
import time
from config import PROACTIVE_VISION
from stt import listen
from llm import ask
from tts import speak
from briefing import get_briefing
from wakeword import start as start_wakeword, wait_for_wake, reset
from memory import WorkingMemory, episodic
from vision import has_scene_changed, describe_scene, ask_about_scene
from face import identify_current_scene

IDLE_TIMEOUT = 120   # seconds of silence before Jarvis goes back to sleep

def summarize_session(log: list[str]) -> str:
    if not log:
        return ""
    recent = log[-8:]
    return "Conversation summary: " + " | ".join(recent)

def _format_face_reply(matches: list[dict]) -> str:
    if not matches:
        return "I don't see any faces in front of the camera right now."
    known = [m["name"] for m in matches if m["name"] != "Unknown"]
    unknown_count = sum(1 for m in matches if m["name"] == "Unknown")

    if known and unknown_count == 0:
        if len(known) == 1:
            return f"That's {known[0]}."
        return f"I see {', '.join(known[:-1])} and {known[-1]}."
    if known and unknown_count > 0:
        return f"I recognize {', '.join(known)}, along with someone I don't recognize."
    if unknown_count == 1:
        return "I see someone in front of the camera, but I don't recognize them."
    return f"I see {unknown_count} people, but I don't recognize any of them."

def run_session():
    """One full active session — from wake to sleep."""
    stop_vision = threading.Event()
    if PROACTIVE_VISION:
        threading.Thread(target=_vision_watch_loop, args=(speak, stop_vision), daemon=True).start()
    try:
        _converse()
    finally:
        stop_vision.set()   # runs on every exit path: sleep, idle timeout, terminate

def _converse():
    working     = WorkingMemory()
    session_log = []
    idle_turns  = 0

    # Deliver the wake-up briefing
    print("\n⚡ Generating briefing...")
    try:
        briefing = get_briefing()
    except Exception:
        briefing = "I'm back online, though I had trouble putting together your briefing."
    print(f"  Jarvis: {briefing}\n")
    speak(briefing)
    working.add("assistant", briefing)

    # Active conversation loop
    while True:
        user_input = listen()

        # Nothing heard — check idle timeout
        if not user_input:
            idle_turns += 1
            if idle_turns >= 3:
                speak("Going back to sleep. Say 'Wake up daddy's home' when you need me.")
                summary = summarize_session(session_log)
                if summary:
                    episodic.store(summary)
                return   # back to wake word loop
            continue

        idle_turns = 0  # reset on speech

        # Sleep commands
        if any(w in user_input.lower() for w in ["go to sleep", "sleep", "goodbye", "shut down"]):
            speak("Alright, going to sleep. I'll be here when you need me.")
            summary = summarize_session(session_log)
            if summary:
                episodic.store(summary)
            return   # back to wake word loop

        # Exit entirely
        if any(w in user_input.lower() for w in ["exit", "quit", "terminate"]):
            speak("Shutting down completely. Goodbye.")
            summary = summarize_session(session_log)
            if summary:
                episodic.store(summary)
            sys.exit(0)

        # Route through LLM — it emits USE_FACE or USE_VISION when the camera is needed
        t_llm = time.perf_counter()
        response = ask(user_input, working)
        llm_elapsed = time.perf_counter() - t_llm

        if "USE_FACE" in response.upper():
            print("\n🪪 Checking face...")
            t0 = time.perf_counter()
            matches = identify_current_scene()
            elapsed = time.perf_counter() - t0
            reply = _format_face_reply(matches)
            print(f"  [⏱️ Face latency: {elapsed:.2f}s | matches: {matches}]")
            print(f"  Jarvis: {reply}\n")
            speak(reply)
            working.add("user", user_input)
            working.add("assistant", reply)
            session_log.append(f"User: {user_input} → Jarvis (face): {reply}")
            continue

        if "USE_VISION" in response.upper():
            print("\n👁️  Looking...")
            t0 = time.perf_counter()
            description = ask_about_scene(user_input)
            elapsed = time.perf_counter() - t0
            print(f"  [⏱️ Vision latency: {elapsed:.2f}s]")
            print(f"  Jarvis: {description}\n")
            speak(description)
            working.add("user", user_input)
            working.add("assistant", description)
            session_log.append(f"User: {user_input} → Jarvis (vision): {description}")
            continue

        print(f"  [⏱️ LLM latency: {llm_elapsed:.2f}s]")
        working.add("user", user_input)
        working.add("assistant", response)
        session_log.append(f"User: {user_input} → Jarvis: {response}")

        print(f"  Jarvis: {response}\n")
        speak(response)

_last_trigger_time = 0
COOLDOWN_SECS = 15

def _vision_watch_loop(speak_fn, stop: threading.Event):
    """Runs in the background during an active session, checks for scene changes."""
    global _last_trigger_time
    while not stop.wait(5):  # check every 5 seconds; wakes immediately when stop is set
        if has_scene_changed() and (time.time() - _last_trigger_time) > COOLDOWN_SECS:
            _last_trigger_time = time.time()
            print("\n👁️  Change detected...")
            description = describe_scene(
                prompt="Something changed in the scene. Briefly note what you notice, in one casual sentence."
            )
            if stop.is_set():   # session ended while the VLM was thinking — stay quiet
                return
            print(f"  Jarvis (proactive): {description}\n")
            speak_fn(description)

def main():
    print("=" * 45)
    print("  J.A.R.V.I.S  —  Local AI Assistant")
    print("  Say 'Wake up daddy's home' to begin")
    print("  Say 'terminate' to exit completely")
    print("=" * 45)

    start_wakeword()  # background thread, always listening

    while True:
        try:
            wait_for_wake()     # blocks until wake phrase heard
            run_session()       # full active session
            reset()             # clear trigger, go back to sleep

        except KeyboardInterrupt:
            print("\n\nShutting down. Goodbye.")
            sys.exit(0)

if __name__ == "__main__":
    main()