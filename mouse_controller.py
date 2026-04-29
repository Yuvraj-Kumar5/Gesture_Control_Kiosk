# =============================================================================
# mouse_controller.py — Win32 Direct Mouse Injection (Low-Latency)
# =============================================================================
# Uses ctypes + Win32 SendInput for direct, driver-level mouse control.
# Falls back to PyAutoGUI if Win32 is unavailable (Linux/macOS).
# PyAutoGUI.FAILSAFE is disabled — move mouse to top-left to quit via KeyboardInterrupt.

import sys
import ctypes
import ctypes.wintypes
import pyautogui

import config

# Disable PyAutoGUI failsafe (handled by our own ESC key)
pyautogui.FAILSAFE = False
pyautogui.PAUSE    = 0      # Remove built-in delay

# ─── Win32 SendInput constants ───────────────────────────────────────────────
MOUSEEVENTF_MOVE        = 0x0001
MOUSEEVENTF_LEFTDOWN    = 0x0002
MOUSEEVENTF_LEFTUP      = 0x0004
MOUSEEVENTF_RIGHTDOWN   = 0x0008
MOUSEEVENTF_RIGHTUP     = 0x0010
MOUSEEVENTF_WHEEL       = 0x0800
MOUSEEVENTF_ABSOLUTE    = 0x8000
MOUSEEVENTF_VIRTUALDESK = 0x4000

INPUT_MOUSE = 0


class _MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx",          ctypes.wintypes.LONG),
        ("dy",          ctypes.wintypes.LONG),
        ("mouseData",   ctypes.wintypes.DWORD),
        ("dwFlags",     ctypes.wintypes.DWORD),
        ("time",        ctypes.wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class _INPUT(ctypes.Structure):
    class _INPUT_UNION(ctypes.Union):
        _fields_ = [("mi", _MOUSEINPUT)]
    _anonymous_ = ("_u",)
    _fields_    = [("type", ctypes.wintypes.DWORD), ("_u", _INPUT_UNION)]


def _send_input(*inputs):
    n_inputs = len(inputs)
    arr      = (_INPUT * n_inputs)(*inputs)
    ctypes.windll.user32.SendInput(n_inputs, arr,
                                   ctypes.sizeof(_INPUT))


def _make_mouse_input(dx, dy, data, flags):
    mi           = _MOUSEINPUT()
    mi.dx        = dx
    mi.dy        = dy
    mi.mouseData = data
    mi.dwFlags   = flags
    mi.time      = 0
    mi.dwExtraInfo = ctypes.cast(
        ctypes.pointer(ctypes.c_ulong(0)),
        ctypes.POINTER(ctypes.c_ulong)
    )
    inp      = _INPUT()
    inp.type = INPUT_MOUSE
    inp.mi   = mi
    return inp


def _screen_to_absolute(x: int, y: int):
    """Convert pixel coords to Win32 normalised absolute coords [0, 65535]."""
    abs_x = int(x * 65535 / (config.SCREEN_W - 1))
    abs_y = int(y * 65535 / (config.SCREEN_H - 1))
    return abs_x, abs_y


# ─── Public MouseController class ────────────────────────────────────────────

class MouseController:
    """
    High-performance mouse controller.

    Internally uses Win32 SendInput on Windows for zero-overhead injection.
    Automatically falls back to PyAutoGUI on other platforms.
    """

    def __init__(self):
        self._use_win32 = sys.platform == "win32"
        self._last_x    : int | None = None
        self._last_y    : int | None = None

    def move(self, x: int, y: int):
        """Move cursor to absolute screen position (x, y)."""
        # Threshold: skip if movement is tiny
        if self._last_x is not None:
            if (abs(x - self._last_x) < config.MOVE_THRESHOLD_PX and
                    abs(y - self._last_y) < config.MOVE_THRESHOLD_PX):
                return

        self._last_x = x
        self._last_y = y

        if self._use_win32:
            # SetCursorPos maps pixels exactly 1:1, avoiding the multi-monitor scaling
            # bugs common with MOUSEEVENTF_ABSOLUTE
            ctypes.windll.user32.SetCursorPos(int(x), int(y))
        else:
            pyautogui.moveTo(x, y)

    def left_click(self):
        """Send a left mouse button click."""
        if self._use_win32:
            ax, ay = _screen_to_absolute(self._last_x or 0,
                                         self._last_y or 0)
            down = _make_mouse_input(ax, ay, 0,
                                     MOUSEEVENTF_LEFTDOWN |
                                     MOUSEEVENTF_ABSOLUTE |
                                     MOUSEEVENTF_VIRTUALDESK)
            up   = _make_mouse_input(ax, ay, 0,
                                     MOUSEEVENTF_LEFTUP   |
                                     MOUSEEVENTF_ABSOLUTE |
                                     MOUSEEVENTF_VIRTUALDESK)
            _send_input(down, up)
        else:
            pyautogui.click()

    def right_click(self):
        """Send a right mouse button click."""
        if self._use_win32:
            ax, ay = _screen_to_absolute(self._last_x or 0,
                                         self._last_y or 0)
            down = _make_mouse_input(ax, ay, 0,
                                     MOUSEEVENTF_RIGHTDOWN |
                                     MOUSEEVENTF_ABSOLUTE  |
                                     MOUSEEVENTF_VIRTUALDESK)
            up   = _make_mouse_input(ax, ay, 0,
                                     MOUSEEVENTF_RIGHTUP   |
                                     MOUSEEVENTF_ABSOLUTE  |
                                     MOUSEEVENTF_VIRTUALDESK)
            _send_input(down, up)
        else:
            pyautogui.rightClick()

    def scroll(self, amount: int):
        """
        Scroll vertically.
        amount > 0 = scroll up, amount < 0 = scroll down.
        """
        if self._use_win32:
            # WHEEL_DELTA = 120 per notch
            data = int(amount * 120)
            inp  = _make_mouse_input(0, 0, data, MOUSEEVENTF_WHEEL)
            _send_input(inp)
        else:
            pyautogui.scroll(amount)
