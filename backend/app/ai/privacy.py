"""Privacy-First Visual Redaction for faces/helmets and vehicle license plates."""

from typing import List
import cv2
import numpy as np
from .tracker import Track


_FACE_CASCADE = None


def _get_face_cascade():
    global _FACE_CASCADE
    if _FACE_CASCADE is None:
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        clf = cv2.CascadeClassifier(cascade_path)
        _FACE_CASCADE = clf if not clf.empty() else False
    return _FACE_CASCADE if _FACE_CASCADE is not False else None


def _blur_region(frame: np.ndarray, x1: int, y1: int, x2: int, y2: int) -> None:
    h, w = frame.shape[:2]
    x1 = max(0, min(w - 1, x1))
    y1 = max(0, min(h - 1, y1))
    x2 = max(x1 + 1, min(w, x2))
    y2 = max(y1 + 1, min(h, y2))
    roi = frame[y1:y2, x1:x2]
    if roi.size == 0:
        return
    kw = max(15, ((x2 - x1) // 3) | 1)
    kh = max(15, ((y2 - y1) // 3) | 1)
    frame[y1:y2, x1:x2] = cv2.GaussianBlur(roi, (kw, kh), 0)


def apply_privacy_blur(frame: np.ndarray, tracks: List[Track]) -> np.ndarray:
    """Blur face/head zones on pedestrians/riders and plate zones on vehicles."""
    redacted = frame.copy()
    cascade = _get_face_cascade()
    gray = cv2.cvtColor(redacted, cv2.COLOR_BGR2GRAY) if cascade is not None else None

    for tr in tracks:
        bx1, by1, bx2, by2 = [int(round(v)) for v in tr.kf.bbox()]
        bw = max(1, bx2 - bx1)
        bh = max(1, by2 - by1)

        if tr.label in {"person", "bicycle", "motorcycle", "scooter"}:
            head_y2 = by1 + int(bh * 0.28)
            _blur_region(redacted, bx1 + int(bw * 0.15), by1, bx2 - int(bw * 0.15), head_y2)

        if tr.label in {"car", "bus", "truck", "motorcycle", "scooter"}:
            # Lower bumper / license-plate band
            plate_y1 = by1 + int(bh * 0.68)
            plate_y2 = by1 + int(bh * 0.92)
            _blur_region(redacted, bx1 + int(bw * 0.2), plate_y1, bx2 - int(bw * 0.2), plate_y2)

    if cascade is not None and gray is not None:
        faces = cascade.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=4, minSize=(18, 18))
        for fx, fy, fw, fh in faces:
            _blur_region(redacted, int(fx), int(fy), int(fx + fw), int(fy + fh))

    return redacted

