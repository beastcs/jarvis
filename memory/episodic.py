import json, os, math, requests, uuid
from datetime import datetime
from config import EPISODIC_FILE, OLLAMA_BASE, EMBED_MODEL, EPISODIC_LIMIT

def _load() -> list:
    if not os.path.exists(EPISODIC_FILE):
        return []
    with open(EPISODIC_FILE) as f:
        return json.load(f)

def _save(episodes: list):
    with open(EPISODIC_FILE, "w") as f:
        json.dump(episodes, f, indent=2)

def _embed(text: str) -> list[float]:
    resp = requests.post(
        f"{OLLAMA_BASE}/api/embeddings",
        json={"model": EMBED_MODEL, "prompt": text}
    )
    return resp.json()["embedding"]

def _cosine(a: list, b: list) -> float:
    dot   = sum(x * y for x, y in zip(a, b))
    normA = math.sqrt(sum(x * x for x in a))
    normB = math.sqrt(sum(x * x for x in b))
    return dot / (normA * normB + 1e-9)

def store(summary: str):
    episodes = _load()
    embedding = _embed(summary)
    episodes.append({
        "id":        str(uuid.uuid4()),
        "timestamp": datetime.now().isoformat(),
        "summary":   summary,
        "embedding": embedding
    })
    _save(episodes)
    print(f"  [📼 Episode saved to memory]")

def recall(query: str) -> str:
    episodes = _load()
    if not episodes:
        return ""
    query_vec = _embed(query)
    scored = sorted(
        episodes,
        key=lambda e: _cosine(query_vec, e["embedding"]),
        reverse=True
    )
    top = scored[:EPISODIC_LIMIT]
    if not top:
        return ""
    lines = ["Relevant things from past conversations:"]
    for ep in top:
        date = ep["timestamp"][:10]
        lines.append(f"  [{date}] {ep['summary']}")
    return "\n".join(lines)