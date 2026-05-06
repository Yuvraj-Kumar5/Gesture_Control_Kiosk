# =============================================================================
# hand_tracker.py — MediaPipe HandLandmarker (Tasks API, v0.10+)
# =============================================================================
# Uses mediapipe.tasks.python.vision.HandLandmarker (VIDEO mode).
# Returns the same dict structure as before so the rest of the pipeline
# is unchanged.

import os
import urllib.request
import cv2
import time
import numpy as np
import mediapipe as mp
from mediapipe.tasks.python          import vision as mp_vision
from mediapipe.tasks.python.core     import base_options as mp_base

import config

# ─── Model auto-download ─────────────────────────────────────────────────────
_MODEL_URL  = ("https://storage.googleapis.com/mediapipe-models/"
               "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task")
_MODEL_PATH = os.path.join(os.path.dirname(__file__), "hand_landmarker.task")


def _ensure_model():
    if not os.path.exists(_MODEL_PATH):
        print("[HandTracker] Downloading hand_landmarker.task model ...")
        urllib.request.urlretrieve(_MODEL_URL, _MODEL_PATH)
        print(f"[HandTracker] Model saved → {_MODEL_PATH}")


# ─── Connection pairs for manual drawing ─────────────────────────────────────
_CONNECTIONS = [
    (0,1),(1,2),(2,3),(3,4),          # Thumb
    (0,5),(5,6),(6,7),(7,8),           # Index
    (0,9),(9,10),(10,11),(11,12),      # Middle
    (0,13),(13,14),(14,15),(15,16),    # Ring
    (0,17),(17,18),(18,19),(19,20),    # Pinky
    (5,9),(9,13),(13,17),              # Palm
]


class HandTracker:
    """
    Wraps MediaPipe HandLandmarker (Tasks API) in VIDEO running mode.

    Usage:
        ht = HandTracker()
        result = ht.process(bgr_frame)   # call every frame, in order
        if result:
            tip = result['index_tip_px']
    """

    def __init__(self):
        _ensure_model()

        base_opts = mp_base.BaseOptions(model_asset_path=_MODEL_PATH)

        opts = mp_vision.HandLandmarkerOptions(
            base_options              = base_opts,
            running_mode              = mp_vision.RunningMode.VIDEO,
            num_hands                 = config.MP_MAX_HANDS,
            min_hand_detection_confidence = config.MP_DETECTION_CONF,
            min_hand_presence_confidence  = config.MP_TRACKING_CONF,
            min_tracking_confidence       = config.MP_TRACKING_CONF,
        )
        self._landmarker = mp_vision.HandLandmarker.create_from_options(opts)
        self._timestamp_ms = 0   # Must be strictly increasing

    def process(self, bgr_frame: np.ndarray) -> dict | None:
        """
        Process one BGR frame (VIDEO mode — timestamps must increase).

        Returns dict with landmark data, or None if no hand detected.
        """
        h, w = bgr_frame.shape[:2]

        # Convert BGR → RGB MediaPipe Image
        rgb = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        # Process in VIDEO mode (smoother, uses tracking state)
        timestamp = int(time.time() * 1000)
        detection = self._landmarker.detect_for_video(mp_image, timestamp)

        if not detection.hand_landmarks:
            return None

        # Use the first detected hand
        lms = detection.hand_landmarks[0]   # list of 21 NormalizedLandmark

        lm_norm = [(lm.x, lm.y, lm.z) for lm in lms]
        lm_px   = [(int(lm.x * w), int(lm.y * h)) for lm in lms]

        return {
            "landmarks_norm" : lm_norm,
            "all_lm_px"      : lm_px,
            "index_tip_norm" : lm_norm[config.LM_INDEX_TIP][:2],
            "thumb_tip_norm" : lm_norm[config.LM_THUMB_TIP][:2],
            "index_tip_px"   : lm_px[config.LM_INDEX_TIP],
            "thumb_tip_px"   : lm_px[config.LM_THUMB_TIP],
            "index_dip_px"   : lm_px[config.LM_INDEX_DIP],
            "middle_tip_px"  : lm_px[config.LM_MIDDLE_TIP],
            "ring_tip_px"    : lm_px[config.LM_RING_TIP],
            "wrist_px"       : lm_px[config.LM_WRIST],
            # No _mp_landmarks object; we draw manually below
        }

    def draw(self, frame: np.ndarray, hand_result: dict | None) -> np.ndarray:
        """Draw landmarks and skeleton onto frame (in-place)."""
        if hand_result is None:
            return frame

        lm_px = hand_result["all_lm_px"]

        # Connections
        for a, b in _CONNECTIONS:
            cv2.line(frame, lm_px[a], lm_px[b],
                     (0, 180, 80), 1, cv2.LINE_AA)

        # Landmark dots
        for lx, ly in lm_px:
            cv2.circle(frame, (lx, ly), 4, config.VIZ_LANDMARK_COLOR, -1)

        return frame

    def close(self):
        """Release mediapipe resources."""
        if self._landmarker:
            self._landmarker.close()
