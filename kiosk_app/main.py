import sys
import os
import cv2
import time
import numpy as np
import torch

# Add parent to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import config
from yolo_tracker import YOLOTracker
from hand_tracker import HandTracker
from mouse_controller import MouseController
from gesture_controller import GestureController

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QThread, pyqtSignal
from ui_components import KioskUI
from launcher import LauncherUI
from atm_ui import ATMKioskUI

def linear_transform(tip_x: int, tip_y: int) -> tuple[int, int]:
    """Simple linear mapping: camera coords (with margins) → screen coords."""
    mx = config.MARGIN_X
    my = config.MARGIN_Y
    cam_w = config.CAMERA_WIDTH  - 2 * mx
    cam_h = config.CAMERA_HEIGHT - 2 * my
    sx = int((tip_x - mx) / cam_w * config.SCREEN_W)
    sy = int((tip_y - my) / cam_h * config.SCREEN_H)
    sx = max(0, min(config.SCREEN_W  - 1, sx))
    sy = max(0, min(config.SCREEN_H - 1, sy))
    return sx, sy


class TrackingThread(QThread):
    cursor_moved   = pyqtSignal(int, int)
    cursor_click   = pyqtSignal(bool)
    cursor_progress= pyqtSignal(float)
    scroll_gesture = pyqtSignal(int)   # +1 = scroll up, -1 = scroll down

    def __init__(self):
        super().__init__()
        self.running = True

        self.yolo  = YOLOTracker()
        self.hand  = HandTracker()
        self.gest  = GestureController()
        self.mouse = MouseController()

    def run(self):
        _device = "cuda" if torch.cuda.is_available() else "cpu"
        if _device == "cuda":
            print(f"[Tracking] GPU: {torch.cuda.get_device_name(0)}")
        else:
            print("[Tracking] Running on CPU (no CUDA)")
        print("[Tracking] Starting camera thread...")
        cap = cv2.VideoCapture(config.CAMERA_INDEX, cv2.CAP_DSHOW)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAMERA_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)
        cap.set(cv2.CAP_PROP_FPS, config.CAMERA_FPS)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        self.yolo.start()
        frame_count = 0

        while self.running:
            ret, full_frame = cap.read()
            if not ret:
                continue

            full_frame = cv2.flip(full_frame, 1)
            frame_count += 1

            if not getattr(config, 'DISABLE_YOLO', False):
                if frame_count % config.YOLO_INTERVAL == 0:
                    self.yolo.push_frame(full_frame)
                roi, x_off, y_off = self.yolo.get_roi(full_frame)
            else:
                roi, x_off, y_off = full_frame, 0, 0

            hand_result = self.hand.process(roi)

            if hand_result:
                # Lift coordinates
                for key in ["index_tip_px", "thumb_tip_px", "middle_tip_px", "ring_tip_px", "wrist_px"]:
                    if key in hand_result:
                        hand_result[key] = (
                            hand_result[key][0] + x_off,
                            hand_result[key][1] + y_off
                        )
                hand_result["all_lm_px"] = [
                    (lx + x_off, ly + y_off) for lx, ly in hand_result["all_lm_px"]
                ]

                tip_x, tip_y = hand_result["index_tip_px"]
                sx, sy = linear_transform(tip_x, tip_y)
            else:
                sx, sy = 0, 0

            # Update Kiosk gesture
            gesture_out = self.gest.update(hand_result, sx, sy)

            if gesture_out.tracking and gesture_out.cursor_x is not None:
                self.mouse.move(gesture_out.cursor_x, gesture_out.cursor_y)
                self.cursor_moved.emit(gesture_out.cursor_x, gesture_out.cursor_y)

            # Check if dwelling or clicking
            is_clicking = gesture_out.state in ["CLICKING", "HOLDING"]
            self.cursor_click.emit(is_clicking)
            if hasattr(gesture_out, 'dwell_progress'):
                self.cursor_progress.emit(gesture_out.dwell_progress)

            if gesture_out.left_click:
                self.mouse.left_click()
                print(f"[CLICK] FIST CLICK @ ({gesture_out.cursor_x}, {gesture_out.cursor_y})")

            # Thumbs Up / Down scroll
            if gesture_out.is_scrolling and gesture_out.scroll != 0:
                direction = 1 if gesture_out.scroll > 0 else -1
                self.mouse.scroll(gesture_out.scroll)
                self.scroll_gesture.emit(direction)

            # Show the camera feed if not headless
            if not getattr(config, 'HEADLESS_MODE', False):
                cv2.imshow("Tracking", full_frame)
                cv2.waitKey(1)

        self.yolo.stop()
        self.hand.close()
        cap.release()
        print("[Tracking] Stopped.")

    def stop(self):
        self.running = False
        self.wait()

def main():
    app = QApplication(sys.argv)

    # Start tracking thread first so hand tracking is ready
    tracker = TrackingThread()
    tracker.start()

    # ── Show launcher ────────────────────────────────────────────────
    launcher = LauncherUI()
    tracker.cursor_moved.connect(launcher.update_cursor)
    tracker.cursor_click.connect(launcher.set_cursor_click)
    tracker.cursor_progress.connect(launcher.set_cursor_progress)
    launcher.show()

    active_window = [None]

    def on_choice(choice):
        # Build the chosen kiosk UI
        if choice == 'atm':
            window = ATMKioskUI()
        else:
            window = KioskUI()

        active_window[0] = window

        # Disconnect from launcher, reconnect to kiosk window
        tracker.cursor_moved.disconnect(launcher.update_cursor)
        tracker.cursor_click.disconnect(launcher.set_cursor_click)
        tracker.cursor_progress.disconnect(launcher.set_cursor_progress)

        tracker.cursor_moved.connect(window.update_cursor)
        tracker.cursor_click.connect(window.set_cursor_click)
        tracker.cursor_progress.connect(window.set_cursor_progress)
        tracker.scroll_gesture.connect(window.scroll_menu)

        window.show()
        launcher.hide()

    launcher.choice_made.connect(on_choice)

    # Execute App
    ret = app.exec_()

    # Clean up
    tracker.stop()
    sys.exit(ret)

if __name__ == '__main__':
    main()
