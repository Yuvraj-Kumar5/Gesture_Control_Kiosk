import sys
import time
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame
)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer, QPoint
from PyQt5.QtGui import QColor, QPainter, QPen, QBrush

# =============================================================================
# Stylesheet
# =============================================================================
LAUNCHER_SS = """
QMainWindow, QWidget {
    background: #080c18;
    font-family: 'Segoe UI', Arial, sans-serif;
    color: #e0e8ff;
}
QWidget#Root { background: transparent; }
#Title {
    font-size: 40px; font-weight: 900; color: #4fc3f7;
    letter-spacing: 6px;
}
#Sub {
    font-size: 17px; color: rgba(160,180,220,0.8); letter-spacing: 2px;
}
QPushButton#CardATM {
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
        stop:0 #0d2137, stop:1 #071428);
    border: 2px solid #1a5276; border-radius: 24px;
    color: #e0e8ff;
}
QPushButton#CardATM:hover {
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
        stop:0 #1a4a6e, stop:1 #0d2137);
    border: 3px solid #3498db;
}
QPushButton#CardMCD {
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
        stop:0 #2d1200, stop:1 #1a0800);
    border: 2px solid #7d3c00; border-radius: 24px;
    color: #e0e8ff;
}
QPushButton#CardMCD:hover {
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
        stop:0 #5d2600, stop:1 #3d1400);
    border: 3px solid #e67e22;
}
#StatusBar {
    background: rgba(0,0,0,0.7);
    border-top: 1px solid rgba(79,195,247,0.2);
    min-height: 48px; max-height: 48px;
}
#StatusItem { font-size: 13px; font-weight: 600; padding: 0 24px; }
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
        pen = QPen(color, 3)
        p.setPen(pen)
        p.setBrush(QBrush(QColor(color.red(), color.green(), color.blue(), 40)))
        p.drawEllipse(self._x - 24, self._y - 24, 48, 48)
        p.setBrush(QBrush(color))
        p.setPen(Qt.NoPen)
        p.drawEllipse(self._x - 5, self._y - 5, 10, 10)

# =============================================================================
# Launcher UI
# =============================================================================
class LauncherUI(QMainWindow):
    choice_made = pyqtSignal(str)   # 'atm' or 'mcd'

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Gesture Kiosk — Select Mode")
        self.setStyleSheet(LAUNCHER_SS)
        self.showFullScreen()

        self._last_cursor_time = 0.0
        self._hand_active = False

        central = QWidget()
        central.setObjectName("Root")
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(80, 50, 80, 0)
        root.setSpacing(0)

        # ── Title ──────────────────────────────────────────────────────
        title = QLabel("GESTURE KIOSK SYSTEM")
        title.setObjectName("Title")
        title.setAlignment(Qt.AlignCenter)
        root.addWidget(title)
        root.addSpacing(10)

        sub = QLabel("Move your hand to hover  •  Pinch to select")
        sub.setObjectName("Sub")
        sub.setAlignment(Qt.AlignCenter)
        root.addWidget(sub)
        root.addSpacing(60)

        # ── Cards ──────────────────────────────────────────────────────
        cards_row = QHBoxLayout()
        cards_row.setSpacing(70)
        cards_row.addStretch()
        cards_row.addWidget(self._make_card(
            "🏧", "ATM Interface", "#4fc3f7",
            "Withdraw  •  Deposit  •  Balance\nTransfer  •  Mini Statement  •  PIN",
            "CardATM", "atm"
        ))
        cards_row.addWidget(self._make_card(
            "🍔", "McDonald's Kiosk", "#FFC72C",
            "Burgers  •  Drinks  •  Sides\nMeals  •  Desserts  •  Beverages",
            "CardMCD", "mcd"
        ))
        cards_row.addStretch()
        root.addLayout(cards_row)
        root.addStretch()

        # ── Status bar ─────────────────────────────────────────────────
        self._status_bar = self._build_status_bar()
        root.addWidget(self._status_bar)

        # ── Cursor overlay ─────────────────────────────────────────────
        self._cursor_overlay = CursorOverlay(central)
        self._cursor_overlay.setGeometry(0, 0, 3840, 2160)  # large enough
        self._cursor_overlay.raise_()

        # Hand-lost detection
        self._check_timer = QTimer()
        self._check_timer.timeout.connect(self._check_hand)
        self._check_timer.start(400)

    # ── Card builder ───────────────────────────────────────────────────
    def _make_card(self, icon, title, accent, description, obj_name, choice):
        btn = QPushButton()
        btn.setObjectName(obj_name)
        btn.setMinimumSize(500, 500)
        btn.setCursor(Qt.PointingHandCursor)
        btn.clicked.connect(lambda: self.choice_made.emit(choice))

        lay = QVBoxLayout(btn)
        lay.setAlignment(Qt.AlignCenter)
        lay.setSpacing(18)

        icon_lbl = QLabel(icon)
        icon_lbl.setAlignment(Qt.AlignCenter)
        icon_lbl.setStyleSheet("font-size: 100px; background: transparent;")

        title_lbl = QLabel(title)
        title_lbl.setAlignment(Qt.AlignCenter)
        title_lbl.setStyleSheet(
            f"font-size: 32px; font-weight: 900; color: {accent}; background: transparent;"
        )

        desc_lbl = QLabel(description)
        desc_lbl.setAlignment(Qt.AlignCenter)
        desc_lbl.setStyleSheet(
            "font-size: 15px; color: rgba(200,215,255,0.75); background: transparent;"
        )

        hint_lbl = QLabel("👆  Pinch to Select")
        hint_lbl.setAlignment(Qt.AlignCenter)
        hint_lbl.setStyleSheet(
            f"font-size: 16px; font-weight: 700; color: {accent}; "
            f"background: rgba(0,0,0,0.3); border-radius: 12px; padding: 10px 20px;"
        )

        lay.addWidget(icon_lbl)
        lay.addWidget(title_lbl)
        lay.addWidget(desc_lbl)
        lay.addSpacing(10)
        lay.addWidget(hint_lbl, alignment=Qt.AlignCenter)
        return btn

    # ── Status bar ─────────────────────────────────────────────────────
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
            lbl.setStyleSheet("color: rgba(180,180,180,0.7);")
            h.addWidget(lbl)
        return bar

    # ── Tracking slots ─────────────────────────────────────────────────
    def update_cursor(self, x, y):
        self._last_cursor_time = time.time()
        self._hand_active = True
        # Convert global → local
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
            self._lbl_hand.setText("⚫  Hand: Not Detected")
            self._lbl_hand.setStyleSheet("color: rgba(180,180,180,0.7);")
            self._lbl_cursor.setText("⚫  Cursor: Inactive")
            self._lbl_cursor.setStyleSheet("color: rgba(180,180,180,0.7);")
            self._lbl_pinch.setText("⚫  Pinch: Standby")
            self._lbl_pinch.setStyleSheet("color: rgba(180,180,180,0.7);")

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.close()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    w = LauncherUI()
    w.show()
    sys.exit(app.exec_())
