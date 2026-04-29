# Touchless Gesture Control — Production Kiosk System

Real-time, touchless mouse control via hand gestures.
Uses YOLOv8 (person detection) + MediaPipe Hands + Perspective Calibration.

---

## Project Structure

```
D:\PROJECT\
├── main.py                ← App entry point
├── hand_tracker.py        ← MediaPipe hands wrapper
├── gesture_controller.py  ← Smoothing, dead-zone, gestures
├── yolo_tracker.py        ← Threaded YOLOv8 person detection
├── mouse_controller.py    ← Win32 mouse injection
├── calibration.py         ← 4-point perspective calibration
├── config.py              ← All tunable parameters
├── calibration.json       ← Auto-saved after first calibration
└── README.md
```

---

## Setup & Run

```bash
# Activate the environment
D:\PROJECT\myenv\Scripts\activate

# Run
python D:\PROJECT\main.py
```

Or directly without activating:

```bash
D:\PROJECT\myenv\Scripts\python.exe D:\PROJECT\main.py
```

---

## First Launch — Calibration

On first run (no `calibration.json` found), the system enters **4-point calibration**:

1. A fullscreen canvas appears with 4 glowing targets (corners).
2. Point your **index finger** at each highlighted target and **hold still**.
3. A progress bar fills as it samples your finger position (~1–2 sec per point).
4. After all 4 points, calibration is saved and the system starts.

> Press **R** at any time to recalibrate.

---

## Key Bindings

| Key | Action |
|-----|--------|
| `ESC` / `Q` | Quit |
| `R` | Recalibrate (4-point) |
| `+` / `-` | Increase / decrease smoothing factor |
| `S` | Print current settings to console |
| `C` | Toggle calibration hint overlay |

---

## Gestures

| Gesture | Action |
|---------|--------|
| Move index finger | Move cursor |
| Pinch (thumb ↔ index finger close) | Left click |
| Pinch (thumb ↔ ring finger close) | Right click |
| Raise middle finger (extended upward) | Scroll |

---

## Tuning Parameters (`config.py`)

| Parameter | Default | Description |
|-----------|---------|-------------|
| `SMOOTH_FACTOR` | `6.0` | Higher = smoother but laggier |
| `DEAD_ZONE_PX` | `5` | Ignore jitter below this pixel delta |
| `MOVE_THRESHOLD_PX` | `2` | Min pixels to actually move mouse |
| `MAX_JUMP_PX` | `300` | Discard frame if jump exceeds this |
| `PINCH_THRESHOLD` | `0.045` | Normalised thumb-index distance for click |
| `CLICK_COOLDOWN_S` | `0.40` | Seconds between clicks |
| `HOLD_CONFIRM_FRAMES` | `8` | Frames to hold pinch before clicking |
| `YOLO_INTERVAL` | `3` | Run YOLO every N frames |
| `YOLO_CONF` | `0.45` | YOLO confidence threshold |
| `CAMERA_INDEX` | `0` | Camera device index |

---

## Pipeline

```
Camera Frame
    │
    ├──► [Every N frames] → YOLOTracker (background thread)
    │                           └─ Detects all persons
    │                           └─ Selects primary user (largest / most central)
    │                           └─ Updates ROI bbox
    │
    ├──► Crop frame to person ROI
    │
    ├──► HandTracker (MediaPipe)
    │        └─ Extracts 21 landmarks
    │        └─ Returns index tip, thumb tip, pixel coords
    │
    ├──► Calibration.transform()
    │        └─ Perspective warp: camera px → screen coords
    │
    ├──► GestureController.update()
    │        └─ Jump rejection
    │        └─ Exponential smoothing
    │        └─ Dead-zone filter
    │        └─ Pinch / scroll / right-click detection
    │
    └──► MouseController
             └─ Win32 SendInput (zero overhead)
             └─ move / left_click / right_click / scroll
```

---

## Requirements

All installed automatically in `myenv`:

- `opencv-python`
- `mediapipe`
- `ultralytics` (YOLOv8)
- `pyautogui`
- `numpy`
