import sys
from stt import listen
from llm import ask
from tts import speak
from briefing import get_briefing
from wakeword import start as start_wakeword, wait_for_wake, reset
from memory import WorkingMemory, episodic

IDLE_TIMEOUT = 120   # seconds of silence before Jarvis goes back to sleep

def summarize_session(log: list[str]) -> str:
    if not log:
        return ""
    recent = log[-8:]
    return "Conversation summary: " + " | ".join(recent)

def run_session():
    """One full active session — from wake to sleep."""
    working     = WorkingMemory()
    session_log = []
    idle_turns  = 0

    # Deliver the wake-up briefing
    print("\n⚡ Generating briefing...")
    briefing = get_briefing()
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