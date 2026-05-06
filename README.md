# 🖐️ Gesture-Controlled Smart Kiosk System

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.x-blue?style=for-the-badge&logo=python" />
  <img src="https://img.shields.io/badge/PyQt5-5.15-41CD52?style=for-the-badge&logo=qt" />
  <img src="https://img.shields.io/badge/MediaPipe-0.10-orange?style=for-the-badge" />
  <img src="https://img.shields.io/badge/YOLOv8-Nano-red?style=for-the-badge" />
  <img src="https://img.shields.io/badge/CUDA-12.1-76B900?style=for-the-badge&logo=nvidia" />
  <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" />
</p>

> **Real-time, fully touchless kiosk interaction using hand gestures via a standard webcam.**  
> No keyboard. No touchscreen. No mouse. Just your hand.

---

## 📖 Overview

This project implements a **gesture-controlled smart kiosk system** that allows users to interact with a digital interface entirely through hand gestures captured by a webcam. It combines:

- **YOLOv8** (CUDA-accelerated) for real-time person detection and ROI cropping
- **MediaPipe HandLandmarker** for 21-point 3D hand landmark extraction
- **Custom gesture state machine** for pinch-click, cursor control, and scroll
- **PyQt5** fullscreen UI with two kiosk modes — **ATM** and **McDonald's food ordering**

Built for scenarios where touchless interaction is critical:
- 🏧 Smart ATM kiosks
- 🍔 Food ordering terminals
- 🏥 Hygiene-sensitive environments
- ♿ Accessibility-first deployments

---

## ✨ Features

| Feature | Description |
|---|---|
| 🤌 **Pinch-to-Move** | Cursor only moves when thumb-index pinch is active |
| 👆 **Click-on-Release** | Left click fires the moment pinch is released |
| ⏱️ **Post-Click Freeze** | 100ms cursor freeze after click prevents accidental double-triggers |
| 🎯 **Cursor Stability** | EMA smoothing + dead-zone + jump rejection eliminates jitter |
| 🏧 **ATM Mode** | Full ATM interface: Withdraw, Deposit, Balance, Transfer, PIN, Statement |
| 🍔 **McDonald's Mode** | Food ordering with cart, categories, search, and checkout |
| 🚀 **CUDA Acceleration** | YOLOv8 runs on GPU (NVIDIA RTX) with FP16 — ~2× faster inference |
| 🎯 **Person Detection ROI** | YOLO crops frame to primary user's body — reduces background noise |
| 👋 **Scroll Gestures** | Thumbs-up / thumbs-down scrolls the menu |
| 📡 **Mode Launcher** | Fullscreen gesture-friendly selector to choose kiosk mode |
| 📊 **Status Bar** | Live indicators: Hand Detected / Cursor Active / Pinch Status |
| 🔧 **Configurable** | All parameters in a single `config.py` — no code changes needed |

---

## 🛠️ Technology Stack

| Component | Technology | Version |
|---|---|---|
| Language | Python | 3.x |
| UI Framework | PyQt5 | 5.15.11 |
| Hand Landmark Detection | MediaPipe HandLandmarker (Tasks API) | 0.10.33 |
| Person Detection | Ultralytics YOLOv8 Nano | 8.4.41 |
| Deep Learning Backend | PyTorch (CUDA) | 2.11.0 |
| Computer Vision | OpenCV | 4.13.0 |
| GPU | NVIDIA RTX 3050 Laptop | CUDA 12.1 |
| Mouse Injection | Win32 `SetCursorPos` / `SendInput` (ctypes) | — |
| Numerical Processing | NumPy | 2.4.4 |

---

## 🖐️ Gesture Controls

| Gesture | How to Do It | Action |
|---|---|---|
| **Pinch Start** | Bring thumb tip and index tip together (< 25px) | Cursor movement unlocked |
| **Pinch + Move** | Hold pinch, move hand | Cursor follows index finger |
| **Pinch Release** | Separate thumb and index (> 35px) | **Left click** fired at release point |
| **Open Hand** | No pinch | Cursor stays frozen — no movement |
| **Thumbs Up** | Curl 4 fingers, extend thumb upward | Scroll UP |
| **Thumbs Down** | Curl 4 fingers, extend thumb downward | Scroll DOWN |
| **Ring Pinch** | Thumb ↔ ring finger pinch (hold 8 frames) | Right click |

> **Design principle:** The cursor only moves when you are actively pinching.  
> This prevents accidental cursor drift when your hand is just resting in frame.

---

## 📁 Project Structure

```
Gesture_Control_Kiosk/
├── config.py                  ← All tunable parameters (single source of truth)
├── hand_tracker.py            ← MediaPipe HandLandmarker wrapper
├── gesture_controller.py      ← EMA smoothing, dead-zone, pinch state machine
├── yolo_tracker.py            ← Threaded YOLOv8 person detector (CUDA)
├── mouse_controller.py        ← Win32 low-latency mouse injection
├── calibration.py             ← 4-point perspective calibration tool
├── calibration.json           ← Auto-saved calibration data
├── requirements.txt           ← Full pinned dependency list
└── kiosk_app/
    ├── main.py                ← Application entry point
    ├── launcher.py            ← Kiosk mode selector (ATM vs McDonald's)
    ├── atm_ui.py              ← ATM kiosk interface
    ├── ui_components.py       ← McDonald's food ordering UI
    └── kiosk_gesture.py       ← Kiosk-specific gesture controller
```

---

## ⚙️ Installation

### Prerequisites

- Windows 10/11
- Python 3.10 or 3.11
- NVIDIA GPU with CUDA 12.x (optional — CPU fallback available)
- Webcam (720p or higher recommended)

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/Yuvraj-Kumar5/Gesture_Control_Kiosk.git
cd Gesture_Control_Kiosk

# 2. Create a virtual environment
python -m venv myenv
myenv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the kiosk app
python kiosk_app/main.py
```

> On first run, the `hand_landmarker.task` model (~7.4 MB) will be auto-downloaded from Google's MediaPipe CDN.

---

## ▶️ Usage

```bash
# Activate environment
D:\Gesture_Control_Kiosk\myenv\Scripts\activate

# Run kiosk application
python kiosk_app/main.py
```

### On Startup
1. A **Launcher screen** appears with two large cards: **ATM** and **McDonald's**
2. **Pinch your hand** to activate cursor movement
3. Move your hand to hover over your preferred kiosk mode
4. **Release the pinch** to select it

### In the Kiosk
- All buttons are **≥ 100px tall** with large hit areas — designed for gesture use
- The **status bar** (bottom) shows real-time hand tracking state
- A **glowing cursor circle** shows where your hand is pointing
- Press `ESC` to exit | `R` to recalibrate | `+`/`-` to adjust smoothing

---

## 🔧 Configuration (`config.py`)

All tunable parameters are in `config.py` — no code modifications needed:

| Parameter | Default | Description |
|---|---|---|
| `EMA_ALPHA` | `0.18` | Smoothing factor — lower = smoother, more history-biased |
| `DEAD_ZONE_PX` | `4` | Movements below this are ignored (kills idle jitter) |
| `MAX_JUMP_PX` | `150` | Discard frames where cursor jumps more than this |
| `PINCH_START_THRESHOLD` | `25 px` | Thumb-index distance to start pinch |
| `PINCH_RELEASE_THRESHOLD` | `35 px` | Distance to release pinch (hysteresis gap prevents flicker) |
| `CLICK_COOLDOWN_S` | `0.25 s` | Min seconds between consecutive clicks |
| `YOLO_INTERVAL` | `2` | Run YOLO every N frames (reduces GPU load) |
| `MARGIN_X / MARGIN_Y` | `220 px` | Virtual trackpad margins — edge deadzone |
| `HEADLESS_MODE` | `True` | Disables OpenCV preview window for performance |

---

## 🏗️ System Architecture

```
Webcam (1280×720 @ 60fps)
    │
    ├── [Every 2 frames] → YOLOv8 (GPU Thread)
    │                          └── Detect person → ROI bounding box
    │
    ├── Crop frame to person ROI (+150px padding)
    │
    ├── MediaPipe HandLandmarker (VIDEO mode)
    │        └── Extract 21 3D landmarks
    │        └── Index tip (cursor), Thumb tip (pinch), Wrist (scale)
    │
    ├── Linear Transform → Camera coords → Screen coords
    │
    ├── GestureController
    │        └── Jump rejection (>150px discarded)
    │        └── EMA Smoothing (α=0.18)
    │        └── Dead-zone filter (4px)
    │        └── Pinch state machine (START → ACTIVE → RELEASE → FREEZE)
    │        └── Scroll detection (thumbs-up/down with hold counter)
    │
    └── MouseController
             └── Win32 SetCursorPos() — zero-latency movement
             └── Win32 SendInput() — click injection
```

---

## 🆕 Latest Updates

### v2.0 — May 2026

- ⚡ **CUDA Optimization**: YOLOv8 now uses FP16 half-precision on GPU for ~2× inference speed. Model warm-up pre-loads CUDA kernels on startup to eliminate cold-start lag.

- 🎯 **Improved Pinch-to-Click Stability**: Complete redesign of the gesture state machine. Cursor now **only moves during active pinch** — open hand = frozen cursor. Eliminates all unintended drift.

- 🏧 **ATM UI Redesign**: New fullscreen ATM interface with 8 large operation buttons (≥110px), persistent bank header with live clock, Fast Cash screen with amount selection, and animated Processing → Success flow.

- 🚀 **Mode Launcher**: New fullscreen launcher lets users choose between ATM and McDonald's kiosk using hand gestures before the main interface loads.

- 📉 **Better Cursor Smoothing**: EMA alpha reduced from 0.35 → 0.18 (more history-biased). Combined with tighter jump rejection for rock-solid stability.

- 🔒 **Reduced Accidental Clicks**: 100ms post-click cursor freeze prevents double-triggers. Pinch hysteresis (25px start / 35px release) prevents state flickering.

- 🎯 **Click-on-Release Model**: Click fires exactly when the pinch is released, not on press — more intuitive and accurate for gesture-based pointing.

---

## 🔮 Future Improvements

- 🗣️ Voice feedback / TTS for accessibility
- 👁️ Eye-tracking fallback when hand not detected
- 🤟 Finger-counting for PIN/numeric input
- 🌐 Web version using MediaPipe.js
- 📱 Multi-hand support (one hand = cursor, other = gestures)
- 🔗 Real banking/payment API integration
- 📍 Dynamic per-user sensitivity calibration

---

## 🗓️ Version History

| Version | Date | Description |
|---|---|---|
| v1.0 | April 2026 | Initial gesture-controlled kiosk with McDonald's UI |
| v1.1 | May 2026 | Added YOLO person detection + GPU acceleration |
| v1.2 | May 2026 | Cursor smoothing, dead-zone, jump rejection |
| v2.0 | May 2026 | ATM UI, launcher, pinch-only cursor, CUDA FP16 |

---

## 📄 License

This project is released under the [MIT License](LICENSE).

---

## 👤 Author

**Yuvraj Kumar**  
GitHub: [@Yuvraj-Kumar5](https://github.com/Yuvraj-Kumar5)

---

<p align="center">Built with 🤖 AI + 🖐️ Gesture Control</p>
