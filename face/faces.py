import json
import os
import cv2
import numpy as np
import requests
from vision import capture_frame

MODELS_DIR = "models"
FACES_FILE = "memory/faces.json"

YUNET_PATH = os.path.join(MODELS_DIR, "face_detection_yunet_2023mar.onnx")
SFACE_PATH = os.path.join(MODELS_DIR, "face_recognition_sface_2021dec.onnx")

YUNET_URL = "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"
SFACE_URL = "https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx"

COSINE_THRESHOLD = 0.363   # OpenCV's recommended SFace match threshold

_detector = None
_recognizer = None


def _ensure_models():
    os.makedirs(MODELS_DIR, exist_ok=True)
    for path, url in [(YUNET_PATH, YUNET_URL), (SFACE_PATH, SFACE_URL)]:
        if not os.path.exists(path):
            print(f"  [⬇️ Downloading {os.path.basename(path)}...]")
            resp = requests.get(url, stream=True, timeout=60)
            resp.raise_for_status()
            with open(path, "wb") as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    f.write(chunk)


def _get_models():
    global _detector, _recognizer
    if _detector is None or _recognizer is None:
        _ensure_models()
        _detector = cv2.FaceDetectorYN.create(YUNET_PATH, "", (320, 320), 0.7, 0.3, 5000)
        _recognizer = cv2.FaceRecognizerSF.create(SFACE_PATH, "")
    return _detector, _recognizer


def _load_db() -> dict:
    if not os.path.exists(FACES_FILE):
        return {}
    with open(FACES_FILE, "r") as f:
        return json.load(f)


def _save_db(db: dict):
    os.makedirs(os.path.dirname(FACES_FILE), exist_ok=True)
    with open(FACES_FILE, "w") as f:
        json.dump(db, f, indent=2)


def _extract_embeddings(frame: np.ndarray) -> list[np.ndarray]:
    detector, recognizer = _get_models()
    h, w = frame.shape[:2]
    detector.setInputSize((w, h))
    _, faces = detector.detect(frame)
    if faces is None:
        return []

    embeddings = []
    for face in faces:
        aligned = recognizer.alignCrop(frame, face)
        feature = recognizer.feature(aligned)
        embeddings.append(feature)
    return embeddings


def enroll_from_frames(name: str, frames: list[np.ndarray]) -> int:
    """Extract embeddings from captured frames and save the averaged vector under `name`."""
    vectors = []
    for frame in frames:
        embs = _extract_embeddings(frame)
        if embs:
            vectors.append(embs[0].flatten())

    if not vectors:
        return 0

    avg = np.mean(vectors, axis=0)
    avg = avg / (np.linalg.norm(avg) + 1e-9)

    db = _load_db()
    db[name] = avg.tolist()
    _save_db(db)
    return len(vectors)


def identify_frame(frame: np.ndarray) -> list[dict]:
    """Return a list of {'name': str, 'score': float} for every face in the frame."""
    embs = _extract_embeddings(frame)
    if not embs:
        return []

    db = _load_db()
    _, recognizer = _get_models()
    results = []

    for emb in embs:
        best_name = "Unknown"
        best_score = 0.0
        for name, saved_vec in db.items():
            target = np.array(saved_vec, dtype=np.float32).reshape(1, -1)
            score = float(recognizer.match(emb, target, cv2.FaceRecognizerSF_FR_COSINE))
            if score > best_score:
                best_score = score
                best_name = name

        if best_score >= COSINE_THRESHOLD:
            results.append({"name": best_name, "score": round(best_score, 3)})
        else:
            results.append({"name": "Unknown", "score": round(best_score, 3)})

    return results


def identify_current_scene() -> list[dict]:
    """Capture a frame safely via vision.py and identify any faces."""
    frame_bytes = capture_frame(hires=False)
    if frame_bytes is None:
        return []
    nparr = np.frombuffer(frame_bytes, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    return identify_frame(frame)