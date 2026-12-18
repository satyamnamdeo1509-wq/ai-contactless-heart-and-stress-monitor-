"""Run a LOCAL webcam, produce experimental rPPG HR, optionally post to own account.

OpenCV camera capture works on the user's computer; a remote server cannot directly open it.
"""
import argparse
import getpass
import time
from collections import deque

import cv2
import numpy as np

from heart_platform.physiology.rppg import estimate_hr


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--api", default="http://127.0.0.1:8000")
    parser.add_argument("--email", default="", help="Optional: log measurements into your account")
    args = parser.parse_args()
    client = None
    headers = {}
    if args.email:
        import httpx
        client = httpx.Client(timeout=10)
        password = getpass.getpass("API account password (not logged): ")
        response = client.post(args.api + "/api/v1/auth/login", json={
            "email": args.email, "password": password,
        })
        response.raise_for_status()
        headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        raise RuntimeError("Unable to open camera: check macOS System Settings > Privacy > Camera")
    detector = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    times, colors = deque(maxlen=1500), deque(maxlen=1500)
    last_evaluation = 0.0
    try:
        print("Camera capture started. Press Q to quit. Research only; NOT a medical device.")
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = detector.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)
            now = time.monotonic()
            if len(faces) == 1:
                x, y, w, h = faces[0]
                # Coarse forehead rectangle; NOT a validated skin-landmark segmentation.
                x1, x2 = x + int(0.3 * w), x + int(0.7 * w)
                y1, y2 = y + int(0.10 * h), y + int(0.25 * h)
                roi = frame[max(0,y1):min(y2,frame.shape[0]), max(0,x1):min(x2,frame.shape[1])]
                if roi.size:
                    bgr = roi.mean(axis=(0, 1))
                    colors.append(bgr[::-1].copy())
                    times.append(now)
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (25, 210, 50), 2)
            else:
                times.clear()
                colors.clear()
            if now - last_evaluation > 6 and times:
                last_evaluation = now
                result = estimate_hr(list(times), list(colors))
                print("rPPG:", result, flush=True)
                if client and result.get("status") == "experimental_estimate":
                    try:
                        response = client.post(args.api + "/api/v1/measurements", headers=headers, json={
                            "source": "camera_experimental", "hr_bpm": result["hr_bpm"],
                            "quality": result["quality"],
                        })
                        response.raise_for_status()
                    except Exception as exc:
                        print("API upload failed:", exc)
            cv2.putText(frame, "Research rPPG / Q=Quit", (15, 35),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            cv2.imshow("Experimental Contactless Monitor", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()
        if client:
            client.close()


if __name__ == "__main__":
    main()
