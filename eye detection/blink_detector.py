"""
blink_detector.py
------------------
Face/eye landmark detection and Eye Aspect Ratio (EAR) based blink counting.

Uses Google's MediaPipe Tasks API (FaceLandmarker) to locate ~478 facial
landmarks per frame, extracts the six points around each eye, and computes
the EAR described in Soukupova & Cech's "Real-Time Eye Blink Detection
using Facial Landmarks".

NOTE: This intentionally uses the newer `mediapipe.tasks` API rather than
the legacy `mp.solutions.face_mesh` API. As of mid-2026, `mp.solutions` is
broken/unavailable in current mediapipe releases (0.10.30+) on many
platforms - see https://github.com/google-ai-edge/mediapipe/issues/6204.
The Tasks API is the actively maintained replacement and does not depend
on `mp.solutions` at all.
"""

import os
import time
import urllib.request
from dataclasses import dataclass

import numpy as np
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import (
    FaceLandmarker,
    FaceLandmarkerOptions,
)
from mediapipe.tasks.python.vision.core.vision_task_running_mode import (
    VisionTaskRunningMode,
)
from mediapipe import Image, ImageFormat

import config


@dataclass
class FrameResult:
    """Everything the rest of the app needs to know about a single frame."""
    face_found: bool
    left_ear: float = 0.0
    right_ear: float = 0.0
    avg_ear: float = 0.0
    eyes_closed: bool = False
    landmarks: object = None  # raw landmark list, for optional drawing


def _euclidean(p1, p2) -> float:
    return float(np.linalg.norm(np.array(p1) - np.array(p2)))


def _eye_aspect_ratio(points) -> float:
    """points: list of 6 (x, y) tuples in EAR-paper order."""
    p1, p2, p3, p4, p5, p6 = points
    vertical_1 = _euclidean(p2, p6)
    vertical_2 = _euclidean(p3, p5)
    horizontal = _euclidean(p1, p4)
    if horizontal == 0:
        return 0.0
    return (vertical_1 + vertical_2) / (2.0 * horizontal)


def _ensure_model_downloaded(path: str, url: str):
    """Download the FaceLandmarker .task model on first run if it's not
    already cached locally next to the script."""
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return
    print(f"[BlinkDetector] Downloading face landmark model to '{path}' "
          f"(one-time download, ~4 MB)...")
    try:
        urllib.request.urlretrieve(url, path)
        print("[BlinkDetector] Model downloaded successfully.")
    except Exception as exc:
        raise RuntimeError(
            f"Could not download the required face landmark model from "
            f"{url}\nCheck your internet connection, or manually download "
            f"the file and place it at '{path}'. Original error: {exc}"
        ) from exc


class BlinkDetector:
    """Tracks EAR frame-to-frame and counts completed blinks."""

    def __init__(self):
        _ensure_model_downloaded(
            config.FACE_LANDMARKER_MODEL_PATH,
            config.FACE_LANDMARKER_MODEL_URL,
        )

        options = FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=config.FACE_LANDMARKER_MODEL_PATH),
            running_mode=VisionTaskRunningMode.VIDEO,
            num_faces=config.MAX_NUM_FACES,
            min_face_detection_confidence=config.MIN_DETECTION_CONFIDENCE,
            min_face_presence_confidence=config.MIN_PRESENCE_CONFIDENCE,
            min_tracking_confidence=config.MIN_TRACKING_CONFIDENCE,
        )
        self._landmarker = FaceLandmarker.create_from_options(options)
        self._start_time_ms = int(time.time() * 1000)

        self.blink_count = 0
        self._consec_closed_frames = 0

    def process(self, frame_bgr) -> FrameResult:
        """Run face-landmark detection on a BGR OpenCV frame and update the
        blink count."""
        h, w = frame_bgr.shape[:2]
        rgb = frame_bgr[:, :, ::-1]  # BGR -> RGB
        mp_image = Image(image_format=ImageFormat.SRGB, data=np.ascontiguousarray(rgb))

        timestamp_ms = int(time.time() * 1000) - self._start_time_ms
        result = self._landmarker.detect_for_video(mp_image, timestamp_ms)

        if not result.face_landmarks:
            self._consec_closed_frames = 0
            return FrameResult(face_found=False)

        landmarks = result.face_landmarks[0]  # first (only) tracked face

        def pt(idx):
            lm = landmarks[idx]
            return (lm.x * w, lm.y * h)

        left_points = [pt(i) for i in config.LEFT_EYE_LANDMARKS]
        right_points = [pt(i) for i in config.RIGHT_EYE_LANDMARKS]

        left_ear = _eye_aspect_ratio(left_points)
        right_ear = _eye_aspect_ratio(right_points)
        avg_ear = (left_ear + right_ear) / 2.0

        eyes_closed_this_frame = avg_ear < config.EAR_THRESHOLD

        if eyes_closed_this_frame:
            self._consec_closed_frames += 1
        else:
            if self._consec_closed_frames >= config.EAR_CONSEC_FRAMES:
                self.blink_count += 1
            self._consec_closed_frames = 0

        eyes_closed_state = self._consec_closed_frames >= config.EAR_CONSEC_FRAMES

        return FrameResult(
            face_found=True,
            left_ear=left_ear,
            right_ear=right_ear,
            avg_ear=avg_ear,
            eyes_closed=eyes_closed_state,
            landmarks=landmarks,
        )

    def close(self):
        self._landmarker.close()
