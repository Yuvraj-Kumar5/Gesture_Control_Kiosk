# =============================================================================
# main.py — Application Entry Point
# =============================================================================
# Pipeline:  Camera → YOLO (threaded) → Crop ROI → MediaPipe → Calibration
#            → GestureController → MouseController → Visualisation
#
# Key-bindings (shown in overlay):
#   ESC / Q  — Quit
#   R        — Recalibrate (re-run 4-point calibration)
#   C        — Toggle calibration overlay
#   +/-      — Increase / decrease smoothing factor live
#   S        — Toggle smoothing on/off

import cv2
import time
import numpy as np
import sys

import config
from hand_tracker      import HandTracker
from yolo_tracker      import YOLOTracker
from calibration       import CalibrationManager
from gesture_controller import GestureController, GestureState
from mouse_controller  import MouseController


# ─── Visualisation helpers ───────────────────────────────────────────────────

def _put(img, text, pos, scale=None, color=None, thickness=None):
    cv2.putText(img, text, pos,
                cv2.FONT_HERSHEY_SIMPLEX,
                scale     or config.VIZ_FONT_SCALE,
                color     or config.VIZ_FPS_COLOR,
                thickness or 1,
                cv2.LINE_AA)


def draw_hud(frame, fps, hand_result, gesture_out,
             has_person, yolo_bbox, show_calib_hint, smooth_factor):
    """Render all on-screen overlays onto `frame` (in-place)."""
    h, w = frame.shape[:2]

    # ── FPS ────────────────────────────────────────────────────────────
    _put(frame, f"FPS: {fps:5.1f}", (10, 28), scale=0.65,
         color=config.VIZ_FPS_COLOR)

    # ── Smoothing ──────────────────────────────────────────────────────
    _put(frame, f"Smooth: {smooth_factor:.1f}  (+/- to change)",
         (10, 52), scale=0.50, color=(180, 180, 180))

    # ── Tracking status ────────────────────────────────────────────────
    status_col = (0, 255, 100) if gesture_out.tracking else (0, 80, 255)
    status_txt = "HAND TRACKED" if gesture_out.tracking else "NO HAND"
    if getattr(gesture_out, 'jump_rejected', False):
        status_txt = "JUMP REJECTED"
        status_col = (0, 165, 255)  # Orange
    _put(frame, status_txt, (10, 76), scale=0.55, color=status_col)

    # ── Person bounding box ────────────────────────────────────────────
    if yolo_bbox and has_person:
        x1, y1, x2, y2 = yolo_bbox
        # Map from full frame → current display frame (which may be cropped)
        # For simplicity we draw a label only; full frame bbox shown in main
        cv2.putText(frame, "USER", (max(0, x1 - 2), max(0, y1 - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                    config.VIZ_BBOX_COLOR, 1, cv2.LINE_AA)

    # ── Gesture state badge ────────────────────────────────────────────
    state_colors = {
        GestureState.IDLE      : (100, 100, 100),
        GestureState.CLICKING  : (0,   0,   255),
        GestureState.HOLDING   : (0,   0,   200),
        GestureState.SCROLLING : (255, 180,  0 ),
        GestureState.RCLICKING : (200,  0,  200),
    }
    sc = state_colors.get(gesture_out.state, (100, 100, 100))
    cv2.rectangle(frame, (w - 170, 8), (w - 8, 42), sc, -1)
    _put(frame, gesture_out.state, (w - 165, 32),
         scale=0.60, color=(255, 255, 255), thickness=1)

    # ── Pinch distance meter ───────────────────────────────────────────
    if hand_result:
        bar_w    = 120
        bar_h    = 10
        bx, by   = w - 170, 52
        # Normalise pinch_dist (which is now in pixels) against the start threshold for the UI bar
        pinch_n  = min(1.0, gesture_out.pinch_dist / getattr(config, 'PINCH_START_THRESHOLD', 30.0))
        fill_w   = int(bar_w * (1.0 - pinch_n))
        cv2.rectangle(frame, (bx, by), (bx + bar_w, by + bar_h), (50, 50, 50), -1)
        bar_color = (0, 200, 100) if pinch_n > 0.3 else (0, 0, 255)
        if fill_w > 0:
            cv2.rectangle(frame, (bx, by), (bx + fill_w, by + bar_h),
                          bar_color, -1)
        _put(frame, "PINCH", (bx - 55, by + 9), scale=0.40,
             color=(180, 180, 180))

    # ── Cursor position overlay ────────────────────────────────────────
    if gesture_out.cursor_x is not None:
        # Draw a small crosshair near the index fingertip in frame space
        if hand_result:
            tip = hand_result["index_tip_px"]
            col = (config.VIZ_CLICK_COLOR if gesture_out.left_click
                   else config.VIZ_CURSOR_COLOR)
            cv2.circle(frame, tip, 10, col, 2)
            cv2.line(frame, (tip[0] - 14, tip[1]),
                     (tip[0] + 14, tip[1]), col, 1)
            cv2.line(frame, (tip[0], tip[1] - 14),
                     (tip[0], tip[1] + 14), col, 1)
            # Show pixel label
            _put(frame, f"({gesture_out.cursor_x},{gesture_out.cursor_y})",
                 (tip[0] + 12, tip[1] - 8), scale=0.38, color=col)

        # Scrolling indicator
        if gesture_out.is_scrolling:
            _put(frame, "SCROLLING", (w // 2 - 55, h - 18),
                 scale=0.6, color=(255, 180, 0), thickness=2)

    # ── Key-bindings footer ────────────────────────────────────────────
    _put(frame, "ESC/Q: Quit  |  +/-: Smooth",
         (10, h - 6), scale=0.38, color=(120, 120, 120))


def draw_person_bbox(frame, bbox, x_off, y_off):
    """Draw YOLO person bounding box on the FULL frame."""
    if bbox is None:
        return
    x1, y1, x2, y2 = bbox
    cv2.rectangle(frame, (x1, y1), (x2, y2),
                  config.VIZ_BBOX_COLOR, 2)


# ─── Main ────────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  Touchless Gesture Control  —  Starting up")
    print("=" * 60)

    # ── Camera ────────────────────────────────────────────────────────
    cap = cv2.VideoCapture(config.CAMERA_INDEX, cv2.CAP_DSHOW)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  config.CAMERA_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)
    cap.set(cv2.CAP_PROP_FPS,          config.CAMERA_FPS)
    cap.set(cv2.CAP_PROP_BUFFERSIZE,   1)   # Minimise buffer lag

    if not cap.isOpened():
        print("[ERROR] Cannot open camera. Check CAMERA_INDEX in config.py")
        sys.exit(1)

    actual_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"[Camera] Resolution: {actual_w}x{actual_h}")

    # Update config with actual resolution (for calibration mapping)
    config.CAMERA_WIDTH  = actual_w
    config.CAMERA_HEIGHT = actual_h

    # ── Modules ───────────────────────────────────────────────────────
    yolo  = YOLOTracker()
    hand  = HandTracker()
    calib = CalibrationManager()
    gest  = GestureController()
    mouse = MouseController()

    yolo.start()
    print("[YOLO] Background thread started")

    # ── Calibration ───────────────────────────────────────────────────
    print("[Calibration] Using Direct Linear Mapping (Calibration bypassed)")

    # ── State ─────────────────────────────────────────────────────────
    smooth_factor    = config.SMOOTH_FACTOR
    show_calib_hint  = True
    frame_count      = 0
    fps              = 0.0
    fps_timer        = time.time()
    fps_interval     = 30   # Measure FPS every N frames

    win_name = "Touchless Gesture Control"
    if not config.HEADLESS_MODE:
        cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(win_name, 960, 540)
        cv2.setWindowProperty(win_name, cv2.WND_PROP_TOPMOST, 1)
    else:
        print("\n[INFO] Running in HEADLESS MODE. No window will be shown.")
        print("       (This prevents Windows from throttling the app in the background)")
        print("       -> Press Ctrl+C in this terminal to quit.\n")

    print("\n[READY]  Controls:")
    if not config.HEADLESS_MODE:
        print("  ESC / Q  →  Quit")
        print("  +/-      →  Smoothing factor")
        print("  S        →  Print current settings")
    print()

    # ── Main loop ─────────────────────────────────────────────────────
    try:
        while True:
            ret, full_frame = cap.read()
            if not ret:
                print("[WARN] Frame read failed — retrying")
                continue

            full_frame = cv2.flip(full_frame, 1)   # Mirror for natural feel
            frame_count += 1

            # ── Feed YOLO every N frames (threaded) ───────────────────────
            if not getattr(config, 'DISABLE_YOLO', False):
                if frame_count % config.YOLO_INTERVAL == 0:
                    yolo.push_frame(full_frame)
                roi, x_off, y_off = yolo.get_roi(full_frame)
                has_person        = yolo.has_person()
            else:
                roi, x_off, y_off = full_frame, 0, 0
                has_person        = True

            # ── Hand tracking inside ROI ──────────────────────────────────
            hand_result = hand.process(roi)

            # Lift landmark pixel coords back to full-frame space
            if hand_result:
                hand_result["index_tip_px"]  = (
                    hand_result["index_tip_px"][0]  + x_off,
                    hand_result["index_tip_px"][1]  + y_off,
                )
                hand_result["thumb_tip_px"]  = (
                    hand_result["thumb_tip_px"][0]  + x_off,
                    hand_result["thumb_tip_px"][1]  + y_off,
                )
                hand_result["index_dip_px"]  = (
                    hand_result["index_dip_px"][0]  + x_off,
                    hand_result["index_dip_px"][1]  + y_off,
                )
                hand_result["middle_tip_px"] = (
                    hand_result["middle_tip_px"][0] + x_off,
                    hand_result["middle_tip_px"][1] + y_off,
                )
                hand_result["ring_tip_px"]   = (
                    hand_result["ring_tip_px"][0]   + x_off,
                    hand_result["ring_tip_px"][1]   + y_off,
                )
                hand_result["wrist_px"]      = (
                    hand_result["wrist_px"][0]      + x_off,
                    hand_result["wrist_px"][1]      + y_off,
                )
                hand_result["all_lm_px"]     = [
                    (lx + x_off, ly + y_off)
                    for lx, ly in hand_result["all_lm_px"]
                ]

                # ── Calibration transform → screen coords ─────────────────
                tip_x, tip_y = hand_result["index_tip_px"]
                sx, sy       = calib.transform(tip_x, tip_y)
                if getattr(config, 'DEBUG_MODE', False):
                    print(f"[DEBUG] Raw Tip: ({tip_x:4d}, {tip_y:4d}) -> Transformed: ({sx:4d}, {sy:4d})")
            else:
                sx, sy = 0, 0

            # ── Gesture processing (with live smooth_factor) ───────────────
            config.SMOOTH_FACTOR = smooth_factor
            gesture_out          = gest.update(hand_result, sx, sy)

            # ── Mouse actions ─────────────────────────────────────────────
            if gesture_out.tracking and gesture_out.cursor_x is not None:
                mouse.move(gesture_out.cursor_x, gesture_out.cursor_y)

            if gesture_out.left_click:
                mouse.left_click()
                print(f"[CLICK]  LEFT  @ ({gesture_out.cursor_x}, {gesture_out.cursor_y})")

            if gesture_out.right_click:
                mouse.right_click()
                print(f"[CLICK]  RIGHT @ ({gesture_out.cursor_x}, {gesture_out.cursor_y})")

            if gesture_out.scroll != 0:
                mouse.scroll(gesture_out.scroll)

            # ── Visualisation ─────────────────────────────────────────────
            if not config.HEADLESS_MODE:
                # Draw on full frame
                draw_person_bbox(full_frame, yolo.get_bbox(), x_off, y_off)

                # Draw landmarks on ROI region (offsets already lifted)
                if hand_result:
                    # Manually draw all landmarks on full_frame
                    for lx, ly in hand_result["all_lm_px"]:
                        cv2.circle(full_frame, (lx, ly), 4,
                                   config.VIZ_LANDMARK_COLOR, -1)
                    # Draw connections
                    connections = [
                        (0,1),(1,2),(2,3),(3,4),          # Thumb
                        (0,5),(5,6),(6,7),(7,8),           # Index
                        (0,9),(9,10),(10,11),(11,12),      # Middle
                        (0,13),(13,14),(14,15),(15,16),    # Ring
                        (0,17),(17,18),(18,19),(19,20),    # Pinky
                        (5,9),(9,13),(13,17),              # Palm
                    ]
                    for a, b in connections:
                        pa = hand_result["all_lm_px"][a]
                        pb = hand_result["all_lm_px"][b]
                        cv2.line(full_frame, pa, pb, (0, 180, 80), 1, cv2.LINE_AA)

                # HUD overlay
                draw_hud(full_frame, fps, hand_result, gesture_out,
                         has_person, yolo.get_bbox(),
                         show_calib_hint, smooth_factor)

                cv2.imshow(win_name, full_frame)

                # ── Key handling ──────────────────────────────────────────────
                key = cv2.waitKey(1) & 0xFF

                if key in (27, ord('q'), ord('Q')):          # ESC or Q — quit
                    break

                elif key == ord('+') or key == ord('='):      # + — more smooth
                    smooth_factor = min(smooth_factor + 0.5, 20.0)
                    print(f"[Smooth] factor → {smooth_factor:.1f}")

                elif key == ord('-'):                          # - — less smooth
                    smooth_factor = max(smooth_factor - 0.5, 1.0)
                    print(f"[Smooth] factor → {smooth_factor:.1f}")

                elif key in (ord('s'), ord('S')):             # S — print settings
                    print(f"\n[Settings]  Smooth={smooth_factor}  "
                          f"DeadZone={config.DEAD_ZONE_PX}px  "
                          f"PinchStart={getattr(config, 'PINCH_START_THRESHOLD', 30.0):.1f}px  "
                          f"Cooldown={config.CLICK_COOLDOWN_S}s\n")

    except KeyboardInterrupt:
        print("\n[INFO] KeyboardInterrupt received — shutting down...")



    # ── Cleanup ───────────────────────────────────────────────────────
    print("\n[Shutdown] Stopping threads...")
    yolo.stop()
    hand.close()
    cap.release()
    cv2.destroyAllWindows()
    print("[Shutdown] Done. Goodbye!")


if __name__ == "__main__":
    main()
