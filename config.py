# =============================================================================
# config.py — Central Configuration & Tunable Parameters
# =============================================================================
# Edit these values to tune performance without touching the core modules.

import pyautogui

# ---------------------------------------------------------------------------
# Screen / Display
# ---------------------------------------------------------------------------
SCREEN_W, SCREEN_H = pyautogui.size()   # Auto-detect screen resolution

# ---------------------------------------------------------------------------
# Camera
# ---------------------------------------------------------------------------
CAMERA_INDEX      = 0       # Webcam index (try 1 or 2 if 0 doesn't work)
CAMERA_WIDTH      = 1280    # Capture resolution width
CAMERA_HEIGHT     = 720     # Capture resolution height
CAMERA_FPS        = 60      # Request camera FPS (driver may cap it)

# ---------------------------------------------------------------------------
# YOLO Person Detection
# ---------------------------------------------------------------------------
YOLO_MODEL        = "yolov8n.pt"   # Nano model — fastest; use yolov8s.pt for accuracy
YOLO_CONF         = 0.45           # Detection confidence threshold
YOLO_INTERVAL     = 2              # Run every 2 frames to reduce GPU overhead
YOLO_ROI_PADDING  = 150            # Pixels to pad around detected person bbox

# ---------------------------------------------------------------------------
# MediaPipe Hands
# ---------------------------------------------------------------------------
MP_MAX_HANDS           = 1         # Only track 1 hand per primary user
MP_DETECTION_CONF      = 0.7
MP_TRACKING_CONF       = 0.6
MP_MODEL_COMPLEXITY    = 0         # 0 = lite (fast), 1 = full (accurate)

# Landmark indices
LM_THUMB_TIP   = 4
LM_INDEX_TIP   = 8
LM_INDEX_DIP   = 7    # Used for anchoring/stabilisation
LM_MIDDLE_TIP  = 12
LM_RING_TIP    = 16
LM_PINKY_TIP   = 20
LM_WRIST       = 0

# ---------------------------------------------------------------------------
# Smoothing & Stability
# ---------------------------------------------------------------------------
SMOOTH_FACTOR       = 3.0   # Higher = smoother but laggier (range: 2-12)
DEAD_ZONE_PX        = 4     # Ignore movements smaller than this — kills idle jitter
MOVE_THRESHOLD_PX   = 2     # Minimum pixel delta to actually move the mouse
HISTORY_SIZE        = 5     # Frames of landmark history for consistency check
MAX_JUMP_PX         = 150   # Discard detections that jump more than this per frame (tighter = fewer edge spikes)

# ---------------------------------------------------------------------------
# Gesture Detection — Pinch Click
# ---------------------------------------------------------------------------
PINCH_START_THRESHOLD   = 25.0    # Pixels distance to enter pinch (tighter = more deliberate)
PINCH_RELEASE_THRESHOLD = 35.0    # Pixels distance to release pinch (higher than start = hysteresis)
CLICK_COOLDOWN_S        = 0.25    # Seconds between consecutive clicks
STABILITY_THRESHOLD_PX  = 5.0     # Max allowed pixel movement for click stability
EMA_ALPHA               = 0.18    # Higher = more responsive cursor; lower = smoother (biased toward previous coords)

# ---------------------------------------------------------------------------
# Dwell Click
# ---------------------------------------------------------------------------
DWELL_TIME_S        = 1.0    # Seconds cursor must stay still to trigger dwell click
DWELL_STABILITY_PX  = 15.0   # Max pixels cursor can move during dwell window

# ---------------------------------------------------------------------------
# Gesture Detection — Scroll (middle-finger curl)
# ---------------------------------------------------------------------------
SCROLL_THRESHOLD    = 0.06    # Normalised distance to trigger scroll mode
SCROLL_SPEED        = 3       # Lines per scroll tick

# ---------------------------------------------------------------------------
# Gesture Detection — Right-Click (ring-finger pinch)
# ---------------------------------------------------------------------------
RCLICK_THRESHOLD    = 0.048
RCLICK_COOLDOWN_S   = 0.50
HOLD_CONFIRM_FRAMES = 8       # Frames gesture must be held before triggering (~0.3 s)

# ---------------------------------------------------------------------------
# Calibration & Mapping
# ---------------------------------------------------------------------------
CALIB_FILE          = "D:/PROJECT/calibration.json"
CALIB_SAMPLES       = 25          # Frames averaged per calibration point
CALIB_HOLD_FRAMES   = 20           # Stable frames required before sampling starts
CALIB_CIRCLE_R      = 18          # Visual target circle radius (px)

# Margins (Virtual Trackpad)
# Prevents the user from having to reach the extreme edges of the camera view
MARGIN_X            = 220   # Ignore camera edges — reduces active zone, eliminates edge lag
MARGIN_Y            = 220    # Same for vertical

# ---------------------------------------------------------------------------
# Visualisation & Debug
# ---------------------------------------------------------------------------
HEADLESS_MODE       = True     # Disables OpenCV window. Prevents massive lag when minimized.
DEBUG_MODE          = False
DISABLE_YOLO        = False    # GPU-accelerated YOLO is fast enough to enable

VIZ_LANDMARK_COLOR  = (0, 255, 120)
VIZ_BBOX_COLOR      = (255, 200, 0)
VIZ_CURSOR_COLOR    = (0, 80, 255)
VIZ_CLICK_COLOR     = (0, 0, 255)
VIZ_FPS_COLOR       = (255, 255, 255)
VIZ_FONT_SCALE      = 0.65
VIZ_LINE_THICKNESS  = 2
