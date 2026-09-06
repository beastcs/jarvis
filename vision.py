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

def capture_frame() -> bytes | None:
    """Grab a single frame from the webcam, return JPEG bytes or None on failure."""
    with _camera_lock:
        cap = cv2.VideoCapture(CAMERA_INDEX)
        if not cap.isOpened():
            print("  [⚠️ Camera not available]")
            return None

        for _ in range(3):   # warm-up, from earlier fix
            cap.read()

        ret, frame = cap.read()
        cap.release()

        if not ret:
            print("  [⚠️ Failed to capture frame]")
            return None

        success, buffer = cv2.imencode(".jpg", frame)
        if not success:
            return None

    return buffer.tobytes()

def describe_scene(prompt: str = "Describe what you see in this image concisely, in 1-2 sentences, as if reporting to someone who can't see it themselves.") -> str:
    """Capture a frame and get a description from the vision model."""
    frame_bytes = capture_frame()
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
            "num_predict": 150,
        }
    }

    try:
        resp = requests.post(f"{OLLAMA_BASE}/api/generate", json=payload, timeout=30)
        resp.raise_for_status()
        return resp.json()["response"].strip()
    except requests.exceptions.RequestException:
        return "I'm having trouble reaching my vision model right now."