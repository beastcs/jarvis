import requests
from config import OLLAMA_BASE, OLLAMA_MODEL
from memory import core, episodic
from news import get_headlines
from datetime import datetime

SYSTEM = """\
You are Jarvis, a highly intelligent personal voice assistant. \
Respond in short, natural spoken sentences only — no markdown, no bullet points, no lists. \
Keep responses under 3 sentences unless the user explicitly asks for detail.

You have a camera, but you cannot see through it directly in this step.
- If the user asks to identify WHO is in front of the camera (e.g. "who is this", \
"do you recognize me", "who is here", "who am I"), respond ONLY with:
USE_FACE
- If the user's request requires looking through the camera at objects, a room, a screen, \
or text (e.g. what is in front of you, what they are holding, reading/explaining something \
on a screen or paper, describing the scene), respond ONLY with:
USE_VISION
Do not add any other words when emitting USE_FACE or USE_VISION. Never pretend to see \
anything yourself.

You do NOT have live internet access except for specific data explicitly given to you \
in this prompt (like weather or news headlines, when provided). You cannot check current \
news, sports scores, stock prices, or any other real-time information beyond what is \
explicitly given to you below. If asked about something you don't have real data for, say \
so honestly — e.g. "I don't have a way to check that right now" — instead of guessing or \
making up an answer. Never invent facts, headlines, statistics, or events.

If the user directly states something true about themselves (their name, a preference, \
a fact about their life or work), append this on a new line at the very end:
REMEMBER: <the fact in one sentence>

Only save facts the user explicitly and clearly stated about themselves in this conversation. \
Never save something you inferred, guessed, mentioned yourself, or read from a news headline. \
If you are not certain the user actually said it, do not save it.

You may emit multiple REMEMBER lines if needed. Never mention the REMEMBER directive to the user.\
"""


def ask(user_text: str, working_memory) -> str:
    # Build context blocks
    parts = [SYSTEM]

    current_time = datetime.now().strftime("%I:%M %p on %A, %B %d")
    parts.append(f"Current date and time: {current_time}")

    core_block = core.get_prompt_block()
    if core_block:
        parts.append(core_block)

    if any(w in user_text.lower() for w in ["news", "headline", "current events"]):
        headlines = get_headlines()
        if not headlines:
            return "Sorry, I couldn't reach the news feed right now."
        parts.append(f"Today's real news headlines:\n{headlines}")

    episode_block = episodic.recall(user_text)
    if episode_block:
        parts.append(episode_block)

    working_block = working_memory.get_prompt_block()
    if working_block:
        parts.append(working_block)

    parts.append(f"User: {user_text}\nJarvis:")
    prompt = "\n\n".join(parts)

    payload = {
        "model":  OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.7,
            "num_predict": 200,
        }
    }

    try:
        resp = requests.post(f"{OLLAMA_BASE}/api/generate", json=payload, timeout=30)
        resp.raise_for_status()
        raw = resp.json()["response"].strip()
    except requests.exceptions.RequestException:
        return "I'm having trouble reaching my brain right now. Is Ollama running?"

    # Parse out REMEMBER directives silently
    lines = raw.split("\n")
    clean = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("REMEMBER:"):
            fact = stripped.replace("REMEMBER:", "").strip()
            core.add_fact(fact)
        else:
            clean.append(line)

    return "\n".join(clean).strip()