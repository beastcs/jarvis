import requests
from datetime import datetime
from config import OLLAMA_BASE, OLLAMA_MODEL, CITY
from memory import core

def _get_time_date() -> str:
    now = datetime.now()
    return now.strftime("%A, %B %d, %Y — %I:%M %p")

def _get_weather() -> str:
    try:
        resp = requests.get(
            f"https://wttr.in/{CITY}?format=3",
            timeout=5
        )
        if resp.status_code == 200:
            return resp.text.strip()
        return "Weather unavailable"
    except Exception:
        return "Weather unavailable"

def _random_fact() -> str:
    try:
        resp = requests.get(
            "https://uselessfacts.jsph.pl/api/v2/facts/random?language=en",
            timeout=5
        )
        if resp.status_code == 200:
            return resp.json().get("text", "")
        return ""
    except Exception:
        return ""

def get_briefing() -> str:
    time_str  = _get_time_date()
    weather   = _get_weather()
    fact      = _random_fact()
    core_info = core.get_prompt_block()

    prompt = f"""\
You are Jarvis, a witty and intelligent voice assistant. 
Give a short, energetic welcome-back briefing spoken naturally — no markdown, no lists.
Keep it under 5 sentences total. Be warm, slightly playful, and personal.

Here is the context:
- Current time and date: {time_str}
- Weather in {CITY}: {weather}
- Random fact to share: {fact}
{f"- What you know about the user: {core_info}" if core_info else ""}

Greet the user like they just walked in the door. Weave all the info together naturally.\
"""

    resp = requests.post(
        f"{OLLAMA_BASE}/api/generate",
        json={
            "model":  OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.9, "num_predict": 180}
        }
    )
    resp.raise_for_status()
    return resp.json()["response"].strip()