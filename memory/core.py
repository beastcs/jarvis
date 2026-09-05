import json, os
from config import CORE_FILE

def _load() -> dict:
    if not os.path.exists(CORE_FILE):
        return {"user_name": "", "facts": []}
    with open(CORE_FILE) as f:
        return json.load(f)

def _save(data: dict):
    with open(CORE_FILE, "w") as f:
        json.dump(data, f, indent=2)

def add_fact(fact: str):
    data = _load()
    if fact not in data["facts"]:
        data["facts"].append(fact)
        _save(data)
        print(f"  [🧠 Core memory saved: {fact}]")

def set_name(name: str):
    data = _load()
    data["user_name"] = name
    _save(data)

def get_prompt_block() -> str:
    data = _load()
    lines = []
    if data.get("user_name"):
        lines.append(f"The user's name is {data['user_name']}.")
    if data.get("facts"):
        lines.append("What you know about the user:")
        lines += [f"  - {f}" for f in data["facts"]]
    return "\n".join(lines)