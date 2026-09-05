from collections import deque
from config import WORKING_TURNS

class WorkingMemory:
    def __init__(self):
        self.history = deque(maxlen=WORKING_TURNS)

    def add(self, role: str, content: str):
        self.history.append({"role": role, "content": content})

    def get_prompt_block(self) -> str:
        if not self.history:
            return ""
        lines = ["Current conversation:"]
        for turn in self.history:
            label = "User" if turn["role"] == "user" else "Jarvis"
            lines.append(f"  {label}: {turn['content']}")
        return "\n".join(lines)

    def get_last_n_as_text(self, n: int = 6) -> str:
        recent = list(self.history)[-n:]
        return " | ".join(
            f"{'User' if t['role'] == 'user' else 'Jarvis'}: {t['content']}"
            for t in recent
        )