import sys
import threading
import time
from stt import listen
from llm import ask
from tts import speak
from briefing import get_briefing
from wakeword import start as start_wakeword, wait_for_wake, reset
from memory import WorkingMemory, episodic
from vision import has_scene_changed, describe_scene, ask_about_scene

IDLE_TIMEOUT = 120   # seconds of silence before Jarvis goes back to sleep

VISION_TRIGGERS = [
    "what do you see", "look at this", "take a look", "what am i holding",
    "what is this", "what's this", "what is that", "what's that",
    "explain this", "explain what", "describe this", "describe what",
    "read this", "read that", "what does this say", "what does it say",
    "what's written", "what is written", "on the screen", "on my screen",
]

def _is_vision_request(text: str) -> bool:
    t = text.lower().replace("\u2019", "'")
    return any(p in t for p in VISION_TRIGGERS)

def summarize_session(log: list[str]) -> str:
    if not log:
        return ""
    recent = log[-8:]
    return "Conversation summary: " + " | ".join(recent)

def run_session():
    """One full active session — from wake to sleep."""
    stop_vision = threading.Event()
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
        
        # Vision trigger
        if _is_vision_request(user_input):
            print("\n👁️  Looking...")
            description = ask_about_scene(user_input)
            print(f"  Jarvis: {description}\n")
            speak(description)
            working.add("user", user_input)
            working.add("assistant", description)
            session_log.append(f"User: {user_input} → Jarvis (vision): {description}")
            continue

        # Exit entirely
        if any(w in user_input.lower() for w in ["exit", "quit", "terminate"]):
            speak("Shutting down completely. Goodbye.")
            summary = summarize_session(session_log)
            if summary:
                episodic.store(summary)
            sys.exit(0)

        # Normal response
        response = ask(user_input, working)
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