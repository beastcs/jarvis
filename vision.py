import cv2
import base64
import requests
import numpy as np
import threading
from config import OLLAMA_BASE, VISION_MODEL, CAMERA_INDEX

_last_frame_gray = None
_camera_lock = threading.Lock()

def has_scene_changed(threshold: float = 25.0) -> bool:
    """Cheap check: has the scene changed meaningfully since the last check?"""
    global _last_frame_gray

    frame_bytes = capture_frame()
    if frame_bytes is None:
        return False

    nparr = np.frombuffer(frame_bytes, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_GRAYSCALE)
    frame_small = cv2.resize(frame, (160, 120))  # downscale — we don't need full res for change detection

    if _last_frame_gray is None:
        _last_frame_gray = frame_small
        return False  # first check, nothing to compare against yet

    diff = cv2.absdiff(_last_frame_gray, frame_small)
    mean_diff = np.mean(diff)
    _last_frame_gray = frame_small

    return mean_diff > threshold

def capture_frame(hires: bool = False) -> bytes | None:
    """Grab a single frame from the webcam, return JPEG bytes or None on failure.
    hires=True asks for 1280x720 so small text is readable (used for user questions)."""
    with _camera_lock:
        cap = cv2.VideoCapture(CAMERA_INDEX)
        if not cap.isOpened():
            print("  [⚠️ Camera not available]")
            return None

        if hires:
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

        for _ in range(8 if hires else 3):   # warm-up (extra after a resolution change)
            cap.read()

        ret, frame = cap.read()
        cap.release()

        if not ret:
            print("  [⚠️ Failed to capture frame]")
            return None

        success, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
        if not success:
            return None

    return buffer.tobytes()

def describe_scene(prompt: str = "Describe what you see in this image concisely, in 1-2 sentences, as if reporting to someone who can't see it themselves.", hires: bool = False, max_tokens: int = 150) -> str:
    """Capture a frame and get a description from the vision model."""
    frame_bytes = capture_frame(hires=hires)
    if frame_bytes is None:
        return "I couldn't access the camera right now."

    image_b64 = base64.b64encode(frame_bytes).decode("utf-8")

    payload = {
        "model": VISION_MODEL,
        "prompt": prompt,
        "images": [image_b64],
        "stream": False,
        "options": {
            "temperature": 0.3,   # low — we want grounded description, not creative flourish
            "num_predict": max_tokens,
        }
    }

    try:
        resp = requests.post(f"{OLLAMA_BASE}/api/generate", json=payload, timeout=60)
        resp.raise_for_status()
        return resp.json()["response"].strip()
    except requests.exceptions.RequestException:
        return "I'm having trouble reaching my vision model right now."


QUESTION_PROMPT = """\
You are the eyes of a voice assistant. The user is pointing a camera at something and said:
"{question}"

Answer what they actually asked, using only what is visible in the image.
- If it is about text or a screen (read this, what does this say, explain what is written), \
read the important visible text, then explain what it means in plain language.
- If it is about an object or a person, say what it is and the details that matter.
- If part of it is blurry, cut off, or too small to read, say what you cannot make out \
instead of guessing.
Reply in short, natural spoken sentences. No markdown, no lists, no bullet points. \
Maximum 4 sentences.\
"""


def ask_about_scene(question: str) -> str:
    """Answer the user's spoken question about what the camera sees."""
    return describe_scene(
        prompt=QUESTION_PROMPT.format(question=question.strip()),
        hires=True,
        max_tokens=250,
    )