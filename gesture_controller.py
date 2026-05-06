# =============================================================================
# gesture_controller.py — Smoothing, Dead-Zone & Gesture State Machine
# =============================================================================
# Decouples gesture logic from raw landmarks.
# Responsible for:
#   • Exponential smoothing (configurable factor)
#   • Dead-zone + movement threshold filtering
#   • Frame-to-frame jump rejection
#   • Pinch-click state machine (with hold-to-confirm)
#   • Scroll gesture (middle-finger raise)
#   • Right-click gesture (ring-finger pinch)

import time
import math
from collections import deque

import numpy as np
import config


# ─── Helpers ────────────────────────────────────────────────────────────────

def _dist_norm(p1: tuple, p2: tuple, hand_scale: float) -> float:
    """Normalised Euclidean distance relative to hand size."""
    dx = p1[0] - p2[0]
    dy = p1[1] - p2[1]
    d  = math.hypot(dx, dy)
    return d / (hand_scale + 1e-6)


def _dist_px(p1: tuple, p2: tuple) -> float:
    """Raw Euclidean distance in pixels."""
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])


def _hand_scale(wrist_px: tuple, index_tip_px: tuple) -> float:
    """
    Approximate hand scale = wrist → index-tip distance (pixels).
    Used to normalise pinch thresholds so they work at any distance.
    """
    return math.hypot(
        wrist_px[0] - index_tip_px[0],
        wrist_px[1] - index_tip_px[1],
    )


# ─── Gesture States ─────────────────────────────────────────────────────────
class GestureState:
    IDLE        = "IDLE"
    CLICKING    = "CLICKING"
    HOLDING     = "HOLDING"
    SCROLLING   = "SCROLLING"
    RCLICKING   = "RCLICKING"


class GestureController:
    """
    Stateful gesture processor.

    Call `update(hand_result, screen_x, screen_y)` each frame.
    Returns a GestureOutput dataclass describing what action to take.
    """

    def __init__(self):
        # ── Smoothing state ──────────────────────────────────────────────
        self._smooth_x : float | None = None
        self._smooth_y : float | None = None

        # ── Consistency / jump rejection ───────────────────────────────
        self._prev_raw_x : float | None = None
        self._prev_raw_y : float | None = None
        self._miss_count : int          = 0

        # Position history for consistency check
        self._history    = deque(maxlen=config.HISTORY_SIZE)

        # ── Gesture state machine ──────────────────────────────────────
        self._state            = GestureState.IDLE
        self._rclick_hold_count= 0
        self._last_click_time  = 0.0
        self._last_rclick_time = 0.0

        # Pinch-to-click State Management
        self.is_pinched              = False
        self.prev_pinched            = False
        self.frozen_x                = None
        self.frozen_y                = None
        # Timestamp until which cursor is frozen after a click (100ms)
        self._post_click_freeze_until: float = 0.0

        # ── Scroll (Thumbs Up / Down) ──────────────────────────────────
        self._scroll_ref_y        : float | None = None
        self._scroll_hold_frames  : int          = 0
        self._last_scroll_time    : float        = 0.0
        self.SCROLL_HOLD_REQUIRED : int          = 12   # frames (~0.2s @ 60fps)
        self.SCROLL_COOLDOWN_S    : float        = 0.4

        # ── Dwell Click ───────────────────────────────────────────────
        self._dwell_start_time : float = 0.0
        self._dwell_ref_x      : float | None = None
        self._dwell_ref_y      : float | None = None

    # ------------------------------------------------------------------ #
    #  Main update                                                        #
    # ------------------------------------------------------------------ #
    def update(self, hand_result: dict | None, raw_sx: int, raw_sy: int):
        """
        Process one frame.

        Args:
            hand_result : output from HandTracker.process(), or None
            raw_sx/sy   : calibrated screen coords (pre-smoothing)

        Returns:
            GestureOutput instance
        """
        out = GestureOutput()

        out.jump_rejected = False
        if hand_result is None:
            # No hand — freeze cursor, reset state
            self._miss_count += 1
            if self._miss_count > config.HISTORY_SIZE:
                self._state            = GestureState.IDLE
                self.is_pinched        = False
                self._scroll_ref_y     = None
                self._prev_raw_x       = None  # Reset jump reference when tracking lost
                self._prev_raw_y       = None
            out.cursor_x = self._smooth_x
            out.cursor_y = self._smooth_y
            out.tracking = False
            return out

        # ── Jump rejection ─────────────────────────────────────────────
        if self._prev_raw_x is not None:
            jump = math.hypot(raw_sx - self._prev_raw_x,
                              raw_sy - self._prev_raw_y)
            if jump > config.MAX_JUMP_PX:
                self._miss_count += 1
                if self._miss_count < 3:
                    out.cursor_x      = self._smooth_x
                    out.cursor_y      = self._smooth_y
                    out.tracking      = True
                    out.jump_rejected = True
                    return out    # Discard this frame as a bad sample

        # Valid frame, reset miss counter
        self._miss_count = 0
        self._prev_raw_x = raw_sx
        self._prev_raw_y = raw_sy

        # ── Exponential smoothing (EMA) ───────────────────────────────────
        alpha = getattr(config, 'EMA_ALPHA', 0.3)
        if self._smooth_x is None:
            self._smooth_x = float(raw_sx)
            self._smooth_y = float(raw_sy)
        else:
            self._smooth_x = alpha * raw_sx + (1 - alpha) * self._smooth_x
            self._smooth_y = alpha * raw_sy + (1 - alpha) * self._smooth_y

        # ── Dead-zone & movement threshold ────────────────────────────
        sx = int(self._smooth_x)
        sy = int(self._smooth_y)

        if len(self._history) > 0:
            last_x, last_y = self._history[-1]
            delta = math.hypot(sx - last_x, sy - last_y)
            if delta < config.DEAD_ZONE_PX:
                sx, sy = last_x, last_y     # Stay put
        self._history.append((sx, sy))

        # ── Stability Check ───────────────────────────────────────────
        is_stable = True
        if len(self._history) >= 3:
            # Check maximum variance or max movement in recent history
            recent_hist = list(self._history)[-3:]
            max_move = max(math.hypot(hx - sx, hy - sy) for hx, hy in recent_hist)
            if max_move > getattr(config, 'STABILITY_THRESHOLD_PX', 5.0):
                is_stable = False

        # ── Gesture detection ──────────────────────────────────────────
        scale = _hand_scale(hand_result["wrist_px"],
                            hand_result["index_tip_px"])

        # Pinch: thumb ↔ index (raw pixels)
        pinch_dist_px = _dist_px(hand_result["thumb_tip_px"],
                                 hand_result["index_tip_px"])

        # Right-click: thumb ↔ ring
        rclick_d = _dist_norm(hand_result["thumb_tip_px"],
                              hand_result["ring_tip_px"], scale)

        # Scroll: middle finger tip Y relative to reference
        mid_y = hand_result["middle_tip_px"][1]

        now = time.time()

        # ── Pinch Detection & Cursor Control ───────────────────────────
        self.prev_pinched = self.is_pinched

        # Hysteresis for pinch state
        if not self.is_pinched and pinch_dist_px < getattr(config, 'PINCH_START_THRESHOLD', 30.0):
            # PINCH START — unlock movement
            self.is_pinched = True
            self._post_click_freeze_until = 0.0   # cancel any lingering freeze
            print("[GESTURE] Pinch START")
        elif self.is_pinched and pinch_dist_px > getattr(config, 'PINCH_RELEASE_THRESHOLD', 45.0):
            # PINCH RELEASE — freeze cursor, fire click, start 100ms hold-off
            self.is_pinched = False
            if (now - self._last_click_time) > getattr(config, 'CLICK_COOLDOWN_S', 0.25):
                # Capture freeze position from current smooth coords
                self.frozen_x = sx
                self.frozen_y = sy
                self._post_click_freeze_until = now + 0.10   # 100ms freeze window
                out.left_click        = True
                self._last_click_time = now
                self._state           = GestureState.CLICKING
                print(f"[GESTURE] Pinch RELEASE → Click fired @ ({sx}, {sy})")

        # ── Cursor output — respect 100ms post-click freeze ────────────
        if now < self._post_click_freeze_until:
            # FROZEN: hold cursor at the captured release position
            sx = self.frozen_x
            sy = self.frozen_y
            self._state = GestureState.CLICKING
        elif self.is_pinched:
            # PINCH ACTIVE: cursor tracks hand normally
            self._state = GestureState.HOLDING
            self.frozen_x = None
            self.frozen_y = None
        else:
            # IDLE: free movement
            if self._state == GestureState.CLICKING:
                # Freeze window just ended — resume
                self.frozen_x = None
                self.frozen_y = None
            self._state = GestureState.IDLE

        # ── Right-Click State Machine ──────────────────────────────────
        if self._state in (GestureState.IDLE, GestureState.HOLDING):
            if rclick_d < config.RCLICK_THRESHOLD:
                self._rclick_hold_count += 1
                if self._rclick_hold_count >= config.HOLD_CONFIRM_FRAMES:
                    if (now - self._last_rclick_time) >= config.RCLICK_COOLDOWN_S:
                        out.right_click        = True
                        self._last_rclick_time = now
                    self._state             = GestureState.RCLICKING
                    self._rclick_hold_count = 0
            else:
                self._rclick_hold_count = 0
        elif self._state == GestureState.RCLICKING:
            if rclick_d >= config.RCLICK_THRESHOLD:
                self._state = GestureState.IDLE

        # Update output cursor position.
        # tracking=True ONLY when pinching or inside the post-click freeze.
        # When hand is open the mouse stays put — no drift, no unwanted movement.
        out.cursor_x = sx
        out.cursor_y = sy
        out.tracking = self.is_pinched or (now < self._post_click_freeze_until)

        # ── Dwell Click Logic ─────────────────────────────────────────
        # DISABLED: dwell click causes unwanted clicks during pinch-to-click workflow.
        # Re-enable once pinch gesture is fully stable.
        # dwell_time_required = getattr(config, 'DWELL_TIME_S', 1.0)
        # dwell_stability_px  = getattr(config, 'DWELL_STABILITY_PX', 15.0)
        # if self._dwell_ref_x is None or self._dwell_ref_y is None:
        #     self._dwell_ref_x   = sx
        #     self._dwell_ref_y   = sy
        #     self._dwell_start_time = now
        #     out.dwell_progress  = 0.0
        # else:
        #     dist = math.hypot(sx - self._dwell_ref_x, sy - self._dwell_ref_y)
        #     if dist > dwell_stability_px:
        #         # Reset dwell
        #         self._dwell_ref_x      = sx
        #         self._dwell_ref_y      = sy
        #         self._dwell_start_time = now
        #         out.dwell_progress     = 0.0
        #     else:
        #         elapsed = now - self._dwell_start_time
        #         out.dwell_progress = min(1.0, elapsed / dwell_time_required)
        #         if elapsed >= dwell_time_required:
        #             if (now - self._last_click_time) > getattr(config, 'CLICK_COOLDOWN_S', 0.25):
        #                 out.left_click         = True
        #                 self._last_click_time  = now
        #                 self._state            = GestureState.CLICKING
        #             # Reset after click
        #             self._dwell_start_time = now
        #             out.dwell_progress     = 0.0
        out.dwell_progress = 0.0   # Always zero while dwell is disabled

        # ── Thumbs Up / Down Scroll ────────────────────────────────────
        # Only trigger scroll when not pinching/clicking
        if not self.is_pinched and hand_result is not None:
            all_lm = hand_result["all_lm_px"]
            scale  = _hand_scale(hand_result["wrist_px"], hand_result["index_tip_px"])
            s_up, s_down = self._detect_thumb_scroll(all_lm, now)
            out.is_scrolling = s_up or s_down
            out.scroll = config.SCROLL_SPEED if s_up else (-config.SCROLL_SPEED if s_down else 0)
        else:
            self._scroll_ref_y = None
            out.is_scrolling   = False
            out.scroll         = 0

        # Store gesture distances for visualisation
        out.pinch_dist  = pinch_dist_px
        out.rclick_dist = rclick_d
        out.state       = self._state

        return out

    # ── Thumbs Up / Down Detection ────────────────────────────────────────────
    def _detect_thumb_scroll(self, all_lm, now):
        """
        Thumbs Up   -> scroll UP
        Thumbs Down -> scroll DOWN
        Fingers must be curled, thumb extends above or below thumb IP joint.
        Requires SCROLL_HOLD_REQUIRED frames held + SCROLL_COOLDOWN_S between ticks.
        """
        wrist     = all_lm[0]
        thumb_tip = all_lm[4]   # thumb tip
        thumb_ip  = all_lm[2]   # thumb IP joint (direction reference)

        # Step 1: Are index/middle/ring/pinky curled?
        tips = [8, 12, 16, 20]
        mcps = [5,  9, 13, 17]
        for tip_i, mcp_i in zip(tips, mcps):
            if _dist_px(all_lm[tip_i], wrist) > _dist_px(all_lm[mcp_i], wrist) * 1.1:
                self._scroll_hold_frames = 0
                return False, False   # finger not curled

        # Step 2: Thumb direction (Y increases downward in image coords)
        up   = thumb_tip[1] < thumb_ip[1] - 15
        down = thumb_tip[1] > thumb_ip[1] + 15
        if not up and not down:
            self._scroll_hold_frames = 0
            return False, False

        # Step 3: Hold counter + cooldown
        self._scroll_hold_frames += 1
        if self._scroll_hold_frames < self.SCROLL_HOLD_REQUIRED:
            return False, False
        if (now - self._last_scroll_time) < self.SCROLL_COOLDOWN_S:
            return False, False

        self._last_scroll_time   = now
        self._scroll_hold_frames = 0
        if up:
            print("[SCROLL] Thumbs UP")
            return True, False
        print("[SCROLL] Thumbs DOWN")
        return False, True

    def reset(self):
        """Reset all state (e.g., after calibration)."""
        self._smooth_x                = None
        self._smooth_y                = None
        self._prev_raw_x              = None
        self._prev_raw_y              = None
        self._history.clear()
        self._state                   = GestureState.IDLE
        self.is_pinched               = False
        self.frozen_x                 = None
        self.frozen_y                 = None
        self._post_click_freeze_until = 0.0
        self._miss_count              = 0
        self._scroll_ref_y            = None
        self._dwell_ref_x             = None
        self._dwell_ref_y             = None


# ─── Output Container ────────────────────────────────────────────────────────
class GestureOutput:
    """Holds the result of one GestureController.update() call."""
    __slots__ = (
        "cursor_x", "cursor_y", "tracking",
        "left_click", "right_click", "scroll", "is_scrolling",
        "pinch_dist", "rclick_dist", "state", "jump_rejected", "dwell_progress"
    )

    def __init__(self):
        self.cursor_x    : int | None  = None
        self.cursor_y    : int | None  = None
        self.tracking    : bool        = False
        self.left_click  : bool        = False
        self.right_click : bool        = False
        self.scroll      : int         = 0
        self.is_scrolling: bool        = False
        self.pinch_dist  : float       = 1.0
        self.rclick_dist : float       = 1.0
        self.state       : str         = GestureState.IDLE
        self.jump_rejected: bool       = False
        self.dwell_progress: float     = 0.0
