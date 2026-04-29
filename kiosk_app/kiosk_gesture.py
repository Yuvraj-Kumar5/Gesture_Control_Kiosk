# =============================================================================
# kiosk_gesture.py — Kiosk Gesture State Machine
# =============================================================================
import time
import math
from collections import deque
import numpy as np
import sys
import os

# Add parent directory to path to import config
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import config

# ─── Helpers ────────────────────────────────────────────────────────────────
def _dist_px(p1: tuple, p2: tuple) -> float:
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])

def _dist_norm(p1: tuple, p2: tuple, hand_scale: float) -> float:
    d = math.hypot(p1[0] - p2[0], p1[1] - p2[1])
    return d / (hand_scale + 1e-6)

class GestureState:
    IDLE         = "IDLE"
    CLICKING     = "CLICKING"
    HOLDING      = "HOLDING"
    SCROLL_UP    = "SCROLL_UP"
    SCROLL_DOWN  = "SCROLL_DOWN"

class GestureOutput:
    __slots__ = (
        "cursor_x", "cursor_y", "tracking", "left_click",
        "state", "jump_rejected", "fist_val",
        "scroll_up", "scroll_down"
    )
    def __init__(self):
        self.cursor_x    : int | None  = None
        self.cursor_y    : int | None  = None
        self.tracking    : bool        = False
        self.left_click  : bool        = False
        self.state       : str         = GestureState.IDLE
        self.jump_rejected: bool       = False
        self.fist_val    : float       = 1.0
        self.scroll_up   : bool        = False
        self.scroll_down : bool        = False

class KioskGestureController:
    """
    Stateful gesture processor for Kiosk.
    Uses:
    - Index Finger Tip for movement.
    - Fist for clicking.
    """
    def __init__(self):
        self._smooth_x   : float | None = None
        self._smooth_y   : float | None = None
        self._prev_raw_x : float | None = None
        self._prev_raw_y : float | None = None
        self._miss_count : int          = 0
        self._history    = deque(maxlen=config.HISTORY_SIZE)

        self._state            = GestureState.IDLE
        self._last_click_time  = 0.0
        self.is_fist           = False
        self.prev_fist         = False
        self.frozen_x          = None
        self.frozen_y          = None

        # Scroll gesture state
        self._last_scroll_time : float = 0.0
        self._scroll_hold_frames : int = 0
        # Require gesture to be held N frames before triggering scroll
        self.SCROLL_HOLD_REQUIRED = 12   # ~0.2s at 60fps
        self.SCROLL_COOLDOWN_S    = 0.4  # seconds between scroll ticks

    def update(self, hand_result: dict | None, raw_sx: int, raw_sy: int) -> GestureOutput:
        out = GestureOutput()
        out.jump_rejected = False

        if hand_result is None:
            self._miss_count += 1
            if self._miss_count > config.HISTORY_SIZE:
                self._state      = GestureState.IDLE
                self.is_fist     = False
                self._prev_raw_x = None
                self._prev_raw_y = None
            out.cursor_x = self._smooth_x
            out.cursor_y = self._smooth_y
            out.tracking = False
            return out

        # Jump rejection
        if self._prev_raw_x is not None:
            jump = math.hypot(raw_sx - self._prev_raw_x, raw_sy - self._prev_raw_y)
            if jump > config.MAX_JUMP_PX:
                self._miss_count += 1
                if self._miss_count < 3:
                    out.cursor_x      = self._smooth_x
                    out.cursor_y      = self._smooth_y
                    out.tracking      = True
                    out.jump_rejected = True
                    return out
        
        self._miss_count = 0
        self._prev_raw_x = raw_sx
        self._prev_raw_y = raw_sy

        # EMA Smoothing
        alpha = getattr(config, 'EMA_ALPHA', 0.3)
        if self._smooth_x is None:
            self._smooth_x = float(raw_sx)
            self._smooth_y = float(raw_sy)
        else:
            self._smooth_x = alpha * raw_sx + (1 - alpha) * self._smooth_x
            self._smooth_y = alpha * raw_sy + (1 - alpha) * self._smooth_y

        # Dead-zone
        sx = int(self._smooth_x)
        sy = int(self._smooth_y)
        if len(self._history) > 0:
            last_x, last_y = self._history[-1]
            delta = math.hypot(sx - last_x, sy - last_y)
            if delta < config.DEAD_ZONE_PX:
                sx, sy = last_x, last_y
        self._history.append((sx, sy))

        # --- Fist Detection ---
        # Get hand scale using wrist to middle MCP
        all_lm = hand_result["all_lm_px"]
        wrist = all_lm[0]
        middle_mcp = all_lm[9]
        hand_scale = _dist_px(wrist, middle_mcp)
        
        tips = [8, 12, 16, 20] # index, middle, ring, pinky tips
        mcps = [5, 9, 13, 17]  # MCPs
        
        # A simple fist metric: distance from tips to wrist, normalized by hand scale
        # For a fist, tips are close to the palm.
        avg_tip_dist = sum(_dist_px(all_lm[tip], wrist) for tip in tips) / len(tips)
        fist_val = avg_tip_dist / (hand_scale + 1e-6)
        out.fist_val = fist_val

        self.prev_fist = self.is_fist
        
        # Hysteresis for Fist (values need tuning: usually fist is < 1.8, open hand > 2.5)
        FIST_THRESHOLD_START = 1.8
        FIST_THRESHOLD_END = 2.2

        if not self.is_fist and fist_val < FIST_THRESHOLD_START:
            self.is_fist = True
        elif self.is_fist and fist_val > FIST_THRESHOLD_END:
            self.is_fist = False

        if self.is_fist:
            self.frozen_x = sx
            self.frozen_y = sy
            self._state = GestureState.HOLDING
        else:
            if self.frozen_x is not None and self.frozen_y is not None:
                sx = self.frozen_x
                sy = self.frozen_y
                self.frozen_x = None
                self.frozen_y = None
            self._state = GestureState.IDLE

        now = time.time()
        # Click on FIST START
        if self.is_fist and not self.prev_fist:
            if (now - self._last_click_time) > getattr(config, 'CLICK_COOLDOWN_S', 0.25):
                out.left_click = True
                self._last_click_time = now
                self._state = GestureState.CLICKING

        out.cursor_x = sx
        out.cursor_y = sy
        out.tracking = True
        out.state = self._state

        # ── Thumbs Up / Thumbs Down → Scroll ──────────────────────────────
        # Only check scroll when NOT already in fist/click state
        if not self.is_fist:
            out.scroll_up, out.scroll_down = self._detect_thumb_scroll(
                all_lm, hand_scale, time.time()
            )
            if out.scroll_up:
                self._state = GestureState.SCROLL_UP
                out.state   = GestureState.SCROLL_UP
            elif out.scroll_down:
                self._state = GestureState.SCROLL_DOWN
                out.state   = GestureState.SCROLL_DOWN

        return out

    # ── Thumbs Up / Down Detection ────────────────────────────────────────
    def _detect_thumb_scroll(self, all_lm, hand_scale, now):
        """
        Thumbs Up  → scroll UP
        Thumbs Down → scroll DOWN

        Logic:
          1. Check that index, middle, ring, pinky are CURLED
             (their tips are close to the palm/wrist).
          2. Check thumb direction:
             - Thumb tip Y < Thumb MCP Y  →  thumb pointing UP
             - Thumb tip Y > Thumb MCP Y  →  thumb pointing DOWN
          3. Require gesture held for SCROLL_HOLD_REQUIRED frames
             and SCROLL_COOLDOWN_S between scroll events.
        """
        wrist     = all_lm[0]
        thumb_tip = all_lm[4]   # LM 4  — thumb tip
        thumb_mcp = all_lm[2]   # LM 2  — thumb IP (good reference)

        # ── Step 1: Are the 4 fingers curled? ─────────────────────────────
        # Tips: index=8, middle=12, ring=16, pinky=20
        # MCPs: index=5, middle=9,  ring=13, pinky=17
        finger_tips = [8, 12, 16, 20]
        finger_mcps = [5,  9, 13, 17]

        fingers_curled = True
        for tip_idx, mcp_idx in zip(finger_tips, finger_mcps):
            tip_dist = _dist_px(all_lm[tip_idx], wrist)
            mcp_dist = _dist_px(all_lm[mcp_idx], wrist)
            # If tip is farther from wrist than MCP, finger is extended
            if tip_dist > mcp_dist * 1.1:
                fingers_curled = False
                break

        if not fingers_curled:
            self._scroll_hold_frames = 0
            return False, False

        # ── Step 2: Thumb direction ────────────────────────────────────────
        # In image coords: Y increases downward
        # Thumb tip ABOVE MCP (smaller Y) → thumbs UP
        # Thumb tip BELOW MCP (larger  Y) → thumbs DOWN
        thumb_extended_up   = thumb_tip[1] < thumb_mcp[1] - 15   # 15px margin
        thumb_extended_down = thumb_tip[1] > thumb_mcp[1] + 15

        if not thumb_extended_up and not thumb_extended_down:
            self._scroll_hold_frames = 0
            return False, False

        # ── Step 3: Hold counter + cooldown ───────────────────────────────
        self._scroll_hold_frames += 1
        if self._scroll_hold_frames < self.SCROLL_HOLD_REQUIRED:
            return False, False   # not held long enough yet

        if (now - self._last_scroll_time) < self.SCROLL_COOLDOWN_S:
            return False, False   # cooldown not elapsed

        # Trigger scroll
        self._last_scroll_time   = now
        self._scroll_hold_frames = 0   # reset so next tick needs hold again

        if thumb_extended_up:
            print("[SCROLL] Thumbs UP  -> scroll UP")
            return True, False
        else:
            print("[SCROLL] Thumbs DOWN -> scroll DOWN")
            return False, True

    def reset(self):
        self._smooth_x = None
        self._smooth_y = None
        self._prev_raw_x = None
        self._prev_raw_y = None
        self._history.clear()
        self._state = GestureState.IDLE
        self.is_fist = False
        self.frozen_x = None
        self.frozen_y = None
        self._miss_count = 0
        self._scroll_hold_frames = 0
        self._last_scroll_time   = 0.0
