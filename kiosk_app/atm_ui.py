import sys
import time
import random
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QGridLayout, QStackedWidget,
    QGraphicsDropShadowEffect, QSizePolicy
)
from PyQt5.QtCore import Qt, QTimer, QPoint, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPen, QBrush, QFont

# =============================================================================
# Stylesheet
# =============================================================================
ATM_SS = """
QMainWindow, QWidget {
    background: #060d1a;
    font-family: 'Segoe UI', Arial, sans-serif;
    color: #d0e4ff;
}
/* ── Header ── */
#Header {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 #050b16, stop:0.5 #0a1929, stop:1 #050b16);
    border-bottom: 2px solid #1a3a5c;
    min-height: 80px; max-height: 80px;
}
#BankName {
    font-size: 28px; font-weight: 900; color: #4fc3f7;
    letter-spacing: 4px;
}
#BankTagline { font-size: 12px; color: rgba(160,200,240,0.6); letter-spacing: 2px; }
#CardSlot {
    background: #0a1929; border: 2px solid #1a5276;
    border-radius: 8px; padding: 6px 18px;
    font-size: 12px; color: rgba(79,195,247,0.7);
    letter-spacing: 1px;
}
/* ── Status bar ── */
#StatusBar {
    background: rgba(0,0,0,0.8);
    border-top: 1px solid rgba(26,90,120,0.5);
    min-height: 46px; max-height: 46px;
}
#StatusItem { font-size: 13px; font-weight: 600; padding: 0 22px; }

/* ── Welcome screen ── */
#WelcomeTitle {
    font-size: 52px; font-weight: 900; color: #4fc3f7;
    letter-spacing: 3px;
}
#WelcomeSub { font-size: 20px; color: rgba(160,200,240,0.8); }
#StartBtn {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 #1565c0, stop:1 #1e88e5);
    color: #fff; font-size: 22px; font-weight: 800;
    border-radius: 18px; min-height: 90px;
    padding: 0 60px; border: none;
}
#StartBtn:hover {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 #1e88e5, stop:1 #42a5f5);
    border: 2px solid #90caf9;
}

/* ── ATM operation buttons ── */
#OpBtn {
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
        stop:0 #0d2137, stop:1 #071428);
    border: 1.5px solid #1a3a5c;
    border-radius: 18px;
    color: #c8deff;
    font-size: 18px; font-weight: 700;
    min-height: 110px;
    padding: 0 16px;
}
#OpBtn:hover {
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
        stop:0 #1a4a6e, stop:1 #0d2540);
    border: 2px solid #4fc3f7;
    color: #ffffff;
}
#OpBtn:pressed { background: #0a3050; }

/* Exit button stands out in red */
#ExitBtn {
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
        stop:0 #3b0000, stop:1 #1a0000);
    border: 1.5px solid #7b1818;
    border-radius: 18px;
    color: #ff8a80; font-size: 18px; font-weight: 700;
    min-height: 110px;
}
#ExitBtn:hover {
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
        stop:0 #6d0000, stop:1 #3b0000);
    border: 2px solid #ef5350; color: #fff;
}

/* ── Fast Cash screen ── */
#AmountBtn {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 #0d2137, stop:1 #0a1929);
    border: 1.5px solid #1a3a5c;
    border-radius: 18px;
    color: #4fc3f7; font-size: 26px; font-weight: 900;
    min-height: 120px;
}
#AmountBtn:hover {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 #1a4a6e, stop:1 #0d2540);
    border: 2px solid #4fc3f7; color: #fff;
}

/* ── Result / Processing screen ── */
#ResultTitle {
    font-size: 52px; font-weight: 900; color: #4fc3f7;
}
#ResultSub {
    font-size: 24px; color: rgba(180,210,255,0.85);
}
#BackBtn {
    background: #0d2137; border: 1.5px solid #1a3a5c;
    border-radius: 14px; color: #c8deff;
    font-size: 18px; font-weight: 700;
    min-height: 80px; min-width: 220px;
}
#BackBtn:hover {
    background: #1a4a6e; border: 2px solid #4fc3f7; color: #fff;
}

/* ── Screen header label inside stack ── */
#ScreenTitle {
    font-size: 26px; font-weight: 800; color: #4fc3f7;
    letter-spacing: 1px;
}
"""

# =============================================================================
# Custom Cursor Overlay
# =============================================================================
class CursorOverlay(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setStyleSheet("background: transparent;")
        self._x = -100
        self._y = -100
        self._clicking = False
        self.raise_()

    def move_cursor(self, x, y):
        self._x = x
        self._y = y
        self.update()

    def set_clicking(self, v):
        self._clicking = v
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if self._x < 0:
            return
        color = QColor(50, 205, 255) if not self._clicking else QColor(255, 80, 50)
        p.setPen(QPen(color, 3))
        p.setBrush(QBrush(QColor(color.red(), color.green(), color.blue(), 40)))
        p.drawEllipse(self._x - 24, self._y - 24, 48, 48)
        p.setBrush(QBrush(color))
        p.setPen(Qt.NoPen)
        p.drawEllipse(self._x - 5, self._y - 5, 10, 10)

# =============================================================================
# ATM Kiosk UI
# =============================================================================
class ATMKioskUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SecureBank ATM")
        self.setStyleSheet(ATM_SS)
        self.showFullScreen()

        self._last_cursor_time = 0.0
        self._hand_active = False

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Header always visible
        root.addWidget(self._build_header())

        # Stacked screens
        self.stack = QStackedWidget()
        root.addWidget(self.stack, stretch=1)

        # Status bar always visible
        root.addWidget(self._build_status_bar())

        # Build screens
        self._build_welcome()
        self._build_menu()
        self._build_fast_cash()
        self._build_processing()

        # Cursor overlay
        self._cursor_overlay = CursorOverlay(central)
        self._cursor_overlay.setGeometry(0, 0, 3840, 2160)
        self._cursor_overlay.raise_()

        # Hand-loss timer
        self._check_timer = QTimer()
        self._check_timer.timeout.connect(self._check_hand)
        self._check_timer.start(400)

    # =========================================================================
    # Screen builders
    # =========================================================================
    def _build_header(self):
        hdr = QWidget()
        hdr.setObjectName("Header")
        h = QHBoxLayout(hdr)
        h.setContentsMargins(32, 0, 32, 0)

        # Card slot visual
        card_slot = QLabel("▬ ▌ CARD SLOT")
        card_slot.setObjectName("CardSlot")

        # Bank name center
        name_col = QVBoxLayout()
        name_col.setAlignment(Qt.AlignCenter)
        bank = QLabel("🏧  SECUREBANK")
        bank.setObjectName("BankName")
        bank.setAlignment(Qt.AlignCenter)
        tag = QLabel("GESTURE-POWERED SMART ATM")
        tag.setObjectName("BankTagline")
        tag.setAlignment(Qt.AlignCenter)
        name_col.addWidget(bank)
        name_col.addWidget(tag)

        # Time display
        self._time_lbl = QLabel()
        self._time_lbl.setStyleSheet(
            "font-size:14px; color: rgba(79,195,247,0.8); letter-spacing:1px;"
        )
        self._time_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self._update_time()
        t = QTimer(self)
        t.timeout.connect(self._update_time)
        t.start(1000)

        h.addWidget(card_slot)
        h.addStretch()
        h.addLayout(name_col)
        h.addStretch()
        h.addWidget(self._time_lbl)
        return hdr

    def _update_time(self):
        from datetime import datetime
        self._time_lbl.setText(datetime.now().strftime("%H:%M:%S\n%d %b %Y"))

    def _build_status_bar(self):
        bar = QWidget()
        bar.setObjectName("StatusBar")
        h = QHBoxLayout(bar)
        h.setAlignment(Qt.AlignCenter)
        self._lbl_hand   = QLabel("⚫  Hand: Not Detected")
        self._lbl_cursor = QLabel("⚫  Cursor: Inactive")
        self._lbl_pinch  = QLabel("⚫  Pinch: Standby")
        for lbl in (self._lbl_hand, self._lbl_cursor, self._lbl_pinch):
            lbl.setObjectName("StatusItem")
            lbl.setStyleSheet("color: rgba(180,180,180,0.6);")
            h.addWidget(lbl)
        return bar

    def _build_welcome(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setAlignment(Qt.AlignCenter)
        lay.setSpacing(20)

        # ATM icon + title
        icon = QLabel("🏧")
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet("font-size: 100px; background: transparent;")

        title = QLabel("Welcome to SecureBank")
        title.setObjectName("WelcomeTitle")
        title.setAlignment(Qt.AlignCenter)

        sub = QLabel("Place your hand in front of the camera to begin")
        sub.setObjectName("WelcomeSub")
        sub.setAlignment(Qt.AlignCenter)

        btn = QPushButton("👆   Touch to Start")
        btn.setObjectName("StartBtn")
        btn.setFixedWidth(420)
        btn.setCursor(Qt.PointingHandCursor)
        btn.clicked.connect(lambda: self.stack.setCurrentWidget(self._menu_w))

        lay.addStretch()
        lay.addWidget(icon)
        lay.addSpacing(10)
        lay.addWidget(title)
        lay.addWidget(sub)
        lay.addSpacing(40)
        lay.addWidget(btn, alignment=Qt.AlignCenter)
        lay.addStretch()
        self.stack.addWidget(w)

    def _build_menu(self):
        self._menu_w = QWidget()
        lay = QVBoxLayout(self._menu_w)
        lay.setContentsMargins(50, 30, 50, 30)
        lay.setSpacing(20)

        title = QLabel("SELECT TRANSACTION")
        title.setObjectName("ScreenTitle")
        title.setAlignment(Qt.AlignCenter)
        lay.addWidget(title)

        # 4×2 grid of large buttons
        grid = QGridLayout()
        grid.setSpacing(22)

        OPERATIONS = [
            ("💵", "Withdraw Cash",    self._go_fast_cash),
            ("💰", "Deposit Money",    lambda: self._go_result("Deposit", "Please insert cash\ninto the deposit slot.")),
            ("💳", "Check Balance",    lambda: self._go_result("Balance", "Account Balance\n₹ 24,850.00")),
            ("📋", "Mini Statement",   lambda: self._go_result("Mini Statement", "Last 5 transactions\nhave been printed.")),
            ("🔁", "Transfer Funds",   lambda: self._go_result("Transfer", "Transfer initiated.\nPlease wait...")),
            ("🔐", "Change PIN",       lambda: self._go_result("Change PIN", "PIN changed\nsuccessfully.")),
            ("⚡", "Fast Cash",        self._go_fast_cash),
            ("🚪", "Exit",             self._go_exit),
        ]

        for i, (icon, label, handler) in enumerate(OPERATIONS):
            row, col = divmod(i, 4)
            obj = "ExitBtn" if label == "Exit" else "OpBtn"
            btn = QPushButton(f"{icon}\n{label}")
            btn.setObjectName(obj)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(handler)
            # Drop shadow
            sh = QGraphicsDropShadowEffect()
            sh.setBlurRadius(20)
            sh.setColor(QColor(0, 100, 200, 60))
            sh.setOffset(0, 4)
            btn.setGraphicsEffect(sh)
            grid.addWidget(btn, row, col)

        lay.addLayout(grid, stretch=1)
        self.stack.addWidget(self._menu_w)

    def _build_fast_cash(self):
        self._fast_w = QWidget()
        lay = QVBoxLayout(self._fast_w)
        lay.setContentsMargins(60, 30, 60, 30)
        lay.setSpacing(20)

        title = QLabel("⚡  SELECT AMOUNT")
        title.setObjectName("ScreenTitle")
        title.setAlignment(Qt.AlignCenter)
        lay.addWidget(title)

        sub = QLabel("Choose a quick withdrawal amount")
        sub.setAlignment(Qt.AlignCenter)
        sub.setStyleSheet("font-size:16px; color: rgba(180,210,255,0.7);")
        lay.addWidget(sub)

        grid = QGridLayout()
        grid.setSpacing(28)
        AMOUNTS = ["₹ 500", "₹ 1,000", "₹ 2,000", "₹ 5,000", "₹ 10,000", "Other Amount"]
        for i, amt in enumerate(AMOUNTS):
            row, col = divmod(i, 3)
            btn = QPushButton(amt)
            btn.setObjectName("AmountBtn")
            btn.setCursor(Qt.PointingHandCursor)
            _amt = amt
            btn.clicked.connect(lambda _, a=_amt: self._go_result(
                "Dispensing Cash", f"Please collect your cash\n{a}"
            ))
            grid.addWidget(btn, row, col)

        lay.addLayout(grid, stretch=1)

        back = QPushButton("← Back to Menu")
        back.setObjectName("BackBtn")
        back.setCursor(Qt.PointingHandCursor)
        back.clicked.connect(lambda: self.stack.setCurrentWidget(self._menu_w))
        lay.addWidget(back, alignment=Qt.AlignCenter)
        self.stack.addWidget(self._fast_w)

    def _build_processing(self):
        self._proc_w = QWidget()
        lay = QVBoxLayout(self._proc_w)
        lay.setAlignment(Qt.AlignCenter)
        lay.setSpacing(24)

        self._proc_icon = QLabel("⏳")
        self._proc_icon.setAlignment(Qt.AlignCenter)
        self._proc_icon.setStyleSheet("font-size:96px; background:transparent;")

        self._proc_title = QLabel("Processing...")
        self._proc_title.setObjectName("ResultTitle")
        self._proc_title.setAlignment(Qt.AlignCenter)

        self._proc_sub = QLabel("")
        self._proc_sub.setObjectName("ResultSub")
        self._proc_sub.setAlignment(Qt.AlignCenter)

        self._back_btn = QPushButton("🏠  Back to Menu")
        self._back_btn.setObjectName("BackBtn")
        self._back_btn.setCursor(Qt.PointingHandCursor)
        self._back_btn.setVisible(False)
        self._back_btn.clicked.connect(self._reset_to_menu)

        lay.addStretch()
        lay.addWidget(self._proc_icon)
        lay.addWidget(self._proc_title)
        lay.addWidget(self._proc_sub)
        lay.addSpacing(40)
        lay.addWidget(self._back_btn, alignment=Qt.AlignCenter)
        lay.addStretch()
        self.stack.addWidget(self._proc_w)

    # =========================================================================
    # Navigation helpers
    # =========================================================================
    def _go_fast_cash(self):
        self.stack.setCurrentWidget(self._fast_w)

    def _go_result(self, title, sub_text):
        self._proc_icon.setText("⏳")
        self._proc_title.setText(title)
        self._proc_sub.setText("Processing your request...")
        self._back_btn.setVisible(False)
        self.stack.setCurrentWidget(self._proc_w)
        QTimer.singleShot(1800, lambda: self._show_result(sub_text))

    def _show_result(self, sub_text):
        self._proc_icon.setText("✅")
        self._proc_title.setStyleSheet("font-size:52px; font-weight:900; color: #4caf50;")
        self._proc_sub.setText(sub_text)
        self._back_btn.setVisible(True)

    def _reset_to_menu(self):
        self._proc_title.setStyleSheet("")   # reset colour
        self.stack.setCurrentWidget(self._menu_w)

    def _go_exit(self):
        self._go_result("Thank You!", "Please collect your card.\nGoodbye!")
        QTimer.singleShot(4000, self._go_welcome)

    def _go_welcome(self):
        self._proc_title.setStyleSheet("")
        self.stack.setCurrentIndex(0)   # welcome

    # =========================================================================
    # Tracking slots (compatible with TrackingThread signals)
    # =========================================================================
    def update_cursor(self, x, y):
        self._last_cursor_time = time.time()
        self._hand_active = True
        local = self.mapFromGlobal(QPoint(x, y))
        self._cursor_overlay.move_cursor(local.x(), local.y())
        self._lbl_hand.setText("🟢  Hand: Detected")
        self._lbl_hand.setStyleSheet("color: #4caf50;")
        self._lbl_cursor.setText("🟢  Cursor: Active")
        self._lbl_cursor.setStyleSheet("color: #4caf50;")

    def set_cursor_click(self, v):
        self._cursor_overlay.set_clicking(v)
        if v:
            self._lbl_pinch.setText("🔴  Pinch: Active")
            self._lbl_pinch.setStyleSheet("color: #ef5350;")
        else:
            self._lbl_pinch.setText("🟡  Pinch: Ready")
            self._lbl_pinch.setStyleSheet("color: #ffd600;")

    def set_cursor_progress(self, v):
        pass

    def scroll_menu(self, d):
        pass

    def _check_hand(self):
        if self._hand_active and (time.time() - self._last_cursor_time) > 1.5:
            self._hand_active = False
            for lbl in (self._lbl_hand, self._lbl_cursor, self._lbl_pinch):
                lbl.setStyleSheet("color: rgba(180,180,180,0.6);")
            self._lbl_hand.setText("⚫  Hand: Not Detected")
            self._lbl_cursor.setText("⚫  Cursor: Inactive")
            self._lbl_pinch.setText("⚫  Pinch: Standby")

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.close()
        elif e.key() in (Qt.Key_Plus, Qt.Key_Equal):
            import config
            config.SMOOTH_FACTOR = min(config.SMOOTH_FACTOR + 0.5, 20.0)
        elif e.key() == Qt.Key_Minus:
            import config
            config.SMOOTH_FACTOR = max(config.SMOOTH_FACTOR - 0.5, 1.0)


if __name__ == '__main__':
    app = QApplication(sys.argv)
    w = ATMKioskUI()
    w.show()
    sys.exit(app.exec_())
