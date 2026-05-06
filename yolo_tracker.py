# =============================================================================
# yolo_tracker.py — Threaded YOLOv8 Person Detection (CUDA-accelerated)
# =============================================================================
# Runs YOLOv8 in a background thread so the main pipeline is never blocked.
# Automatically uses GPU (CUDA) if available for faster inference.

import threading
import time
import cv2
import numpy as np
import torch
from ultralytics import YOLO

import config

# ── Device selection ──────────────────────────────────────────────────────────
_DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
if _DEVICE == "cuda":
    _GPU_NAME = torch.cuda.get_device_name(0)
    print(f"[YOLOTracker] Using GPU: {_GPU_NAME} (CUDA {torch.version.cuda})")
else:
    print("[YOLOTracker] CUDA not available — falling back to CPU")


class YOLOTracker:
    """
    Background-threaded YOLOv8 person detector.

    Usage:
        tracker = YOLOTracker()
        tracker.start()
        ...
        roi = tracker.get_roi(frame)   # Returns cropped frame + offset
        tracker.stop()
    """

    def __init__(self):
        self._model = YOLO(config.YOLO_MODEL, verbose=False)

        # Move model to GPU if available and enable FP16 for ~2x faster inference
        if _DEVICE == "cuda":
            self._model.to(_DEVICE)
            self._half = True   # FP16 half-precision
        else:
            self._half = False

        # Warm-up on the target device — pre-loads CUDA kernels so no cold-start
        print(f"[YOLOTracker] Warming up model on {_DEVICE.upper()}...")
        self._model.predict(
            np.zeros((64, 64, 3), dtype=np.uint8),
            verbose=False, conf=config.YOLO_CONF, classes=[0],
            device=_DEVICE, half=self._half,
        )
        print("[YOLOTracker] Warm-up done.")

        self._lock      = threading.Lock()
        self._bbox      = None          # (x1, y1, x2, y2) of primary user
        self._frame     = None          # Latest frame sent for detection
        self._running   = False
        self._thread    = None
        self._new_frame = threading.Event()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def start(self):
        """Start background detection thread."""
        self._running = True
        self._thread  = threading.Thread(target=self._run, daemon=True,
                                         name="YOLOThread")
        self._thread.start()

    def stop(self):
        """Gracefully stop the background thread."""
        self._running = False
        self._new_frame.set()           # Unblock the thread if waiting
        if self._thread:
            self._thread.join(timeout=2)

    def push_frame(self, frame: np.ndarray):
        """Send a new frame for detection (non-blocking)."""
        with self._lock:
            self._frame = frame.copy()
        self._new_frame.set()

    def get_roi(self, frame: np.ndarray):
        """
        Return (roi_crop, x_offset, y_offset) for the primary user,
        or the full frame if no person is detected.
        """
        with self._lock:
            bbox = self._bbox

        if bbox is None:
            return frame, 0, 0

        x1, y1, x2, y2 = bbox
        h, w = frame.shape[:2]
        pad = config.YOLO_ROI_PADDING

        # Clamp with padding
        rx1 = max(0, x1 - pad)
        ry1 = max(0, y1 - pad)
        rx2 = min(w, x2 + pad)
        ry2 = min(h, y2 + pad)

        return frame[ry1:ry2, rx1:rx2], rx1, ry1

    def has_person(self) -> bool:
        with self._lock:
            return self._bbox is not None

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------
    def _run(self):
        """Background detection loop."""
        while self._running:
            self._new_frame.wait(timeout=0.5)
            self._new_frame.clear()

            with self._lock:
                frame = self._frame

            if frame is None or not self._running:
                continue

            # Downscale for speed
            small = cv2.resize(frame, (640, 360))
            scale_x = frame.shape[1] / 640
            scale_y = frame.shape[0] / 360

            try:
                results = self._model.predict(
                    small,
                    conf=config.YOLO_CONF,
                    classes=[0],        # class 0 = person
                    verbose=False,
                    imgsz=640,
                    device=_DEVICE,
                    half=self._half,    # FP16 on GPU = ~2x faster
                )
            except Exception:
                continue

            bbox = self._select_primary(results, scale_x, scale_y,
                                        frame.shape[1], frame.shape[0])
            with self._lock:
                self._bbox = bbox

    def _select_primary(self, results, sx, sy, fw, fh):
        """
        From all detected persons, pick the primary user:
        - Prefer the largest bounding box area
        - Tie-break: closest to frame centre
        """
        boxes = []
        if results and results[0].boxes is not None:
            for box in results[0].boxes.xyxy.cpu().numpy():
                x1, y1, x2, y2 = (int(box[0] * sx), int(box[1] * sy),
                                   int(box[2] * sx), int(box[3] * sy))
                boxes.append((x1, y1, x2, y2))

        if not boxes:
            return None

        cx, cy = fw / 2, fh / 2

        def score(b):
            x1, y1, x2, y2 = b
            area = (x2 - x1) * (y2 - y1)
            bx   = (x1 + x2) / 2
            by   = (y1 + y2) / 2
            dist = ((bx - cx) ** 2 + (by - cy) ** 2) ** 0.5
            # Larger area = better; weight area 10x over distance
            return area * 10 - dist

        return max(boxes, key=score)

    def get_bbox(self):
        """Return raw bbox (x1, y1, x2, y2) or None."""
        with self._lock:
            return self._bbox
