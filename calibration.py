# =============================================================================
# calibration.py — 4-Point Perspective Calibration Module
# =============================================================================
# Guides the user to point at 4 screen corners, captures averaged camera
# coordinates, then computes a perspective-transform matrix used by
# gesture_controller.py to map finger positions → screen coordinates.

import json
import time
import cv2
import numpy as np

import config


# ─── On-screen calibration targets (screen-space) ──────────────────────────
# Order: top-left, top-right, bottom-left, bottom-right
SCREEN_PTS = np.float32([
    [0,               0               ],
    [config.SCREEN_W, 0               ],
    [0,               config.SCREEN_H ],
    [config.SCREEN_W, config.SCREEN_H ],
])

POINT_LABELS = [
    "TOP-LEFT",
    "TOP-RIGHT",
    "BOTTOM-LEFT",
    "BOTTOM-RIGHT",
]

# Colours
C_ACTIVE  = (0,   255, 120)   # Green  — current target
C_DONE    = (80,  80,  255)   # Blue   — captured targets
C_PENDING = (120, 120, 120)   # Grey   — not yet reached
C_TEXT    = (255, 255, 255)
C_BAR_BG  = (30,  30,  30)
C_BAR_FG  = (0,   200, 100)


class CalibrationManager:
    """
    4-corner calibration with progress visualisation.

    Workflow:
        mgr = CalibrationManager()
        if mgr.load():           # Try to use saved calibration
            ...
        else:
            success = mgr.run(cap, hand_tracker)   # Interactive calibration
        coords = mgr.transform(finger_x_norm, finger_y_norm, roi_w, roi_h)
    """

    def __init__(self):
        self.matrix     : np.ndarray | None = None
        self.cam_pts    : list              = []   # Raw averaged camera pts

    # ------------------------------------------------------------------ #
    #  Persistence                                                        #
    # ------------------------------------------------------------------ #
    def save(self):
        """Persist calibration matrix to JSON."""
        data = {
            "matrix"  : self.matrix.tolist() if self.matrix is not None else None,
            "cam_pts" : self.cam_pts,
        }
        with open(config.CALIB_FILE, "w") as f:
            json.dump(data, f, indent=2)
        print(f"[Calibration] Saved → {config.CALIB_FILE}")

    def load(self) -> bool:
        """
        Load calibration from file.
        Returns True if a valid matrix was loaded.
        """
        try:
            with open(config.CALIB_FILE, "r") as f:
                data = json.load(f)
            m = data.get("matrix")
            if m is None:
                return False
            self.matrix  = np.float32(m)
            self.cam_pts = data.get("cam_pts", [])
            print(f"[Calibration] Loaded from {config.CALIB_FILE}")
            return True
        except (FileNotFoundError, json.JSONDecodeError, ValueError):
            return False

    def is_valid(self) -> bool:
        return self.matrix is not None

    # ------------------------------------------------------------------ #
    #  Interactive calibration                                            #
    # ------------------------------------------------------------------ #
    def run(self, cap: cv2.VideoCapture, hand_tracker) -> bool:
        """
        Full interactive 4-point calibration session.

        Args:
            cap          : OpenCV VideoCapture (already opened)
            hand_tracker : HandTracker instance

        Returns True on success, False if aborted (ESC).
        """
        cam_pts        = []
        point_idx      = 0
        samples        = []
        hold_counter   = 0
        status_msg     = ""

        win_name = "Calibration"
        cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
        cv2.setWindowProperty(win_name, cv2.WND_PROP_FULLSCREEN,
                              cv2.WINDOW_FULLSCREEN)

        while point_idx < 4:
            ret, frame = cap.read()
            if not ret:
                continue
            frame = cv2.flip(frame, 1)

            # Build a full-screen canvas matching actual screen resolution
            canvas = np.zeros((config.SCREEN_H, config.SCREEN_W, 3),
                               dtype=np.uint8)
            canvas[:] = (20, 20, 30)   # Dark background

            h_frame, w_frame = frame.shape[:2]

            # ── Hand detection ──────────────────────────────────────────
            result = hand_tracker.process(frame, mode="VIDEO")
            hand_tracker.draw(frame, result)

            # ── Draw camera preview (top-right corner) ──────────────────
            prev_h, prev_w = 240, 320
            preview = cv2.resize(frame, (prev_w, prev_h))
            px_off  = config.SCREEN_W - prev_w - 20
            py_off  = 20
            canvas[py_off:py_off+prev_h, px_off:px_off+prev_w] = preview

            # ── Draw all calibration targets ────────────────────────────
            target_px = [
                (80,                     80                    ),   # TL
                (config.SCREEN_W - 80,   80                    ),   # TR
                (80,                     config.SCREEN_H - 80  ),   # BL
                (config.SCREEN_W - 80,   config.SCREEN_H - 80  ),   # BR
            ]
            for i, (tx, ty) in enumerate(target_px):
                if i < point_idx:
                    col = C_DONE
                    cv2.circle(canvas, (tx, ty), config.CALIB_CIRCLE_R, col, -1)
                    cv2.putText(canvas, "✓", (tx - 10, ty + 8),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)
                elif i == point_idx:
                    col = C_ACTIVE
                    # Pulsing ring
                    tick  = int(time.time() * 4) % 2
                    rad   = config.CALIB_CIRCLE_R + tick * 6
                    cv2.circle(canvas, (tx, ty), rad, col, 3)
                    cv2.circle(canvas, (tx, ty), config.CALIB_CIRCLE_R, col, -1)
                else:
                    col = C_PENDING
                    cv2.circle(canvas, (tx, ty), config.CALIB_CIRCLE_R, col, 2)
                cv2.putText(canvas, POINT_LABELS[i],
                            (tx - 55, ty + config.CALIB_CIRCLE_R + 22),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, col, 1, cv2.LINE_AA)

            # ── Main instruction text ───────────────────────────────────
            instr = (f"Point your INDEX FINGER at  [{POINT_LABELS[point_idx]}]"
                     f"  and hold still")
            cv2.putText(canvas, instr,
                        (config.SCREEN_W // 2 - 400, config.SCREEN_H // 2 - 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, C_TEXT, 2, cv2.LINE_AA)

            # ── Progress bar ────────────────────────────────────────────
            bar_x, bar_y  = config.SCREEN_W // 2 - 200, config.SCREEN_H // 2 + 20
            bar_w, bar_h  = 400, 22
            cv2.rectangle(canvas, (bar_x, bar_y),
                          (bar_x + bar_w, bar_y + bar_h), C_BAR_BG, -1)
            filled = int(bar_w * len(samples) / config.CALIB_SAMPLES)
            if filled > 0:
                cv2.rectangle(canvas, (bar_x, bar_y),
                              (bar_x + filled, bar_y + bar_h), C_BAR_FG, -1)
            pct = int(100 * len(samples) / config.CALIB_SAMPLES)
            cv2.putText(canvas, f"{pct}%",
                        (bar_x + bar_w + 10, bar_y + 16),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, C_TEXT, 1, cv2.LINE_AA)

            # ── Point counter ───────────────────────────────────────────
            cv2.putText(canvas,
                        f"Point {point_idx + 1} / 4   |  Press ESC to abort",
                        (config.SCREEN_W // 2 - 200, config.SCREEN_H // 2 + 70),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (180, 180, 180), 1, cv2.LINE_AA)

            # ── Live finger cursor ──────────────────────────────────────
            if result:
                fx_n, fy_n = result["index_tip_norm"]
                # Map normalised camera→canvas for live preview
                fx_screen = int(fx_n * config.SCREEN_W)
                fy_screen = int(fy_n * config.SCREEN_H)
                cv2.circle(canvas, (fx_screen, fy_screen), 12,
                           (0, 255, 255), 3)

                # Collect samples when finger is stable
                hold_counter += 1
                if hold_counter >= config.CALIB_HOLD_FRAMES:
                    samples.append((fx_n * w_frame, fy_n * h_frame))
                    if len(samples) >= config.CALIB_SAMPLES:
                        avg_x = float(np.mean([s[0] for s in samples]))
                        avg_y = float(np.mean([s[1] for s in samples]))
                        cam_pts.append([avg_x, avg_y])
                        samples     = []
                        hold_counter = 0
                        point_idx   += 1
            else:
                hold_counter = 0

            cv2.imshow(win_name, canvas)
            key = cv2.waitKey(1) & 0xFF
            if key == 27:   # ESC — abort
                cv2.destroyWindow(win_name)
                return False

        # ── Compute perspective transform ───────────────────────────────
        self.cam_pts = cam_pts
        src = np.float32(cam_pts)
        dst = np.float32([
            [0,               0               ],
            [config.SCREEN_W, 0               ],
            [0,               config.SCREEN_H ],
            [config.SCREEN_W, config.SCREEN_H ],
        ])
        self.matrix = cv2.getPerspectiveTransform(src, dst)
        self.save()

        # ── Success screen ──────────────────────────────────────────────
        canvas[:] = (20, 50, 20)
        cv2.putText(canvas, "Calibration Complete!",
                    (config.SCREEN_W // 2 - 260, config.SCREEN_H // 2),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.4, (0, 255, 120), 3, cv2.LINE_AA)
        cv2.putText(canvas, "Starting in 2 seconds...",
                    (config.SCREEN_W // 2 - 220, config.SCREEN_H // 2 + 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200, 200, 200), 2, cv2.LINE_AA)
        cv2.imshow(win_name, canvas)
        cv2.waitKey(2000)
        cv2.destroyWindow(win_name)
        return True

    # ------------------------------------------------------------------ #
    #  Coordinate Transformation                                          #
    # ------------------------------------------------------------------ #
    def transform(self, x_px: float, y_px: float) -> tuple[int, int]:
        """
        Transform a raw camera-pixel point (inside the full frame) to
        screen coordinates using the perspective matrix.

        Args:
            x_px, y_px : pixel position of fingertip in the FULL camera frame

        Returns:
            (screen_x, screen_y) clamped to screen bounds
        """
        # FORCE simple linear mapping with margins
        if True:
            eff_w = config.CAMERA_WIDTH - (2 * config.MARGIN_X)
            eff_h = config.CAMERA_HEIGHT - (2 * config.MARGIN_Y)
            
            nx = (x_px - config.MARGIN_X) / max(1.0, float(eff_w))
            ny = (y_px - config.MARGIN_Y) / max(1.0, float(eff_h))
            
            return (
                int(np.clip(nx * config.SCREEN_W, 0, config.SCREEN_W - 1)),
                int(np.clip(ny * config.SCREEN_H, 0, config.SCREEN_H - 1)),
            )

        pt  = np.float32([[[x_px, y_px]]])
        out = cv2.perspectiveTransform(pt, self.matrix)
        sx  = int(np.clip(out[0][0][0], 0, config.SCREEN_W  - 1))
        sy  = int(np.clip(out[0][0][1], 0, config.SCREEN_H - 1))
        return sx, sy
