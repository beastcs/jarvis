import time
import cv2
import numpy as np
from vision import capture_frame
from face.faces import enroll_from_frames, identify_current_scene

def main():
    name = input("Enter name to enroll: ").strip()
    if not name:
        print("Name cannot be empty.")
        return

    print(f"\nCapturing 5 frames for '{name}'. Look at the camera and move slightly between shots...")
    frames = []
    for i in range(1, 6):
        time.sleep(1.0)
        frame_bytes = capture_frame(hires=False)
        if frame_bytes is None:
            print(f"  Shot {i}/5 failed (camera error)")
            continue
        frame = cv2.imdecode(np.frombuffer(frame_bytes, np.uint8), cv2.IMREAD_COLOR)
        frames.append(frame)
        print(f"  Shot {i}/5 captured")

    saved = enroll_from_frames(name, frames)
    if saved == 0:
        print("\n❌ No face detected in any shot. Check lighting and try again.")
        return

    print(f"\n✅ Enrolled '{name}' using {saved}/5 frames.")

    print("\nRunning live verification...")
    t0 = time.perf_counter()
    matches = identify_current_scene()
    elapsed = (time.perf_counter() - t0) * 1000
    print(f"Result: {matches} ({elapsed:.1f} ms)")

if __name__ == "__main__":
    main()