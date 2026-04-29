import sys
import random
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QGridLayout, QFrame, QScrollArea,
    QGraphicsDropShadowEffect, QStackedWidget, QLineEdit, QSizePolicy
)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer, QPropertyAnimation, QPoint, QEasingCurve
from PyQt5.QtGui import QPixmap, QColor, QPainter, QPen, QFont

# =============================================================================
# ASSETS BASE PATH
# =============================================================================
ASSETS = "d:/PROJECT/kiosk_app/assets"

# =============================================================================
# MENU ITEMS  (name, price, image, category)
# =============================================================================
ALL_ITEMS = [
    # Burgers
    ("Aloo Tikki Burger", 3.99, f"{ASSETS}/aloo_tikki.png", "Burgers"),
    ("Chicken Burger",    4.99, f"{ASSETS}/chicken.png",    "Burgers"),
    # Drinks
    ("Cola",             1.49, f"{ASSETS}/drink.png",      "Drinks"),
    # Sides
    ("French Fries",     2.49, f"{ASSETS}/fries.png",      "Sides"),
    ("Nuggets x6",       3.99, f"{ASSETS}/nuggets.png",    "Sides"),
    # Desserts
    ("Ice Cream Cone",   1.29, f"{ASSETS}/icecream.png",   "Desserts"),
    ("McFlurry Oreo",    2.99, f"{ASSETS}/mcflurry.png",   "Desserts"),
    # Meals
    ("Small Meal",       5.99, f"{ASSETS}/small_meal.png", "Meals"),
    ("Large Meal",       7.99, f"{ASSETS}/large_meal.png", "Meals"),
    # Beverages  (scroll down to see these!)
    ("Mango Shake",      2.99, f"{ASSETS}/drink.png",      "Beverages"),
    ("Chocolate Shake",  3.49, f"{ASSETS}/drink.png",      "Beverages"),
    ("Lemon Soda",       1.99, f"{ASSETS}/drink.png",      "Beverages"),
    ("Orange Juice",     2.49, f"{ASSETS}/drink.png",      "Beverages"),
    ("Masala Chai",      1.49, f"{ASSETS}/drink.png",      "Beverages"),
    ("Cold Coffee",      2.99, f"{ASSETS}/drink.png",      "Beverages"),
]

CATEGORIES = ["All", "Burgers", "Drinks", "Sides", "Meals", "Desserts", "Beverages"]

# =============================================================================
# STYLESHEET
# =============================================================================
STYLESHEET = """
QMainWindow, QWidget#CentralWidget {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #1a0a00, stop:0.5 #2d1200, stop:1 #1a0a00);
}
QWidget { font-family: 'Segoe UI', Arial, sans-serif; }
QLabel  { color: #f5f5f5; }

QPushButton {
    border: none; border-radius: 12px;
    background: rgba(255,255,255,0.1);
    color: #f5f5f5; font-weight: 700; font-size: 14px; padding: 6px 12px;
}
QPushButton:hover {
    background: #DA020E; color: #ffffff; border: 2px solid #FFC72C;
}
QPushButton:pressed { background: #9b0009; }

QScrollBar:vertical {
    background: rgba(255,255,255,0.04); width: 6px; border-radius: 3px;
}
QScrollBar::handle:vertical { background: #FFC72C; border-radius: 3px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { height: 0; }

QLineEdit {
    background: rgba(255,255,255,0.08); border: 1px solid rgba(255,199,44,0.4);
    border-radius: 18px; padding: 8px 16px; color: #f5f5f5; font-size: 15px;
}

/* ── Named elements ── */
#SidePanel {
    background: rgba(0,0,0,0.55);
    border-right: 1px solid rgba(255,199,44,0.25);
}
#Logo {
    font-size: 28px; font-weight: 900; color: #FFC72C; letter-spacing: 2px;
    padding: 12px 0 4px 0;
}
#CartTitle { font-size: 18px; font-weight: 800; color: #FFC72C; }
#TotalBox {
    background: rgba(255,199,44,0.12); border: 1px solid rgba(255,199,44,0.4);
    border-radius: 10px; padding: 8px 12px;
    font-size: 17px; font-weight: 700; color: #FFC72C;
}
#CheckoutBtn {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #27ae60, stop:1 #2ecc71);
    color: #fff; font-size: 16px; font-weight: 800; padding: 14px; border-radius: 14px;
}
#CheckoutBtn:hover {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #1e8449, stop:1 #27ae60);
    border: 2px solid #2ecc71;
}
#CatBtn {
    background: rgba(255,255,255,0.08); color: #ccc;
    font-size: 13px; font-weight: 600;
    border-radius: 20px; padding: 7px 16px;
}
#CatBtn:checked { background: #DA020E; color: #fff; border: 1.5px solid #FFC72C; }
#CatBtn:hover:!checked { background: rgba(218,2,14,0.35); color: #FFC72C; }

#ItemCard {
    background: rgba(255,255,255,0.07);
    border: 1px solid rgba(255,255,255,0.12);
    border-radius: 16px;
}
#ItemCard:hover {
    background: rgba(218,2,14,0.25);
    border: 1.5px solid #FFC72C;
}
#ItemName  { font-size: 14px; font-weight: 700; color: #ffffff; }
#ItemPrice { font-size: 13px; color: #FFC72C; font-weight: 700; }
#AddBtn {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #DA020E, stop:1 #ff5722);
    color: white; font-size: 12px; font-weight: 700;
    padding: 6px; border-radius: 10px;
}
#AddBtn:hover {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #ff1a2e, stop:1 #ff8c00);
    border: 1.5px solid #FFC72C;
}

/* ── Home screen ── */
#HomeScreen {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #1a0a00, stop:0.5 #2d1200, stop:1 #1a0a00);
}
#HomeTitle { font-size: 64px; font-weight: 900; color: #FFC72C; letter-spacing: 3px; }
#HomeSub   { font-size: 26px; color: rgba(255,255,255,0.75); }
#StartBtn  {
    background: #DA020E; color: #fff; font-size: 24px; font-weight: 800;
    padding: 22px 60px; border-radius: 18px;
}
#StartBtn:hover { background: #ff1a2e; border: 2px solid #FFC72C; }

/* ── Cart item row ── */
#CartRow { border-bottom: 1px solid rgba(255,199,44,0.15); }
#CartItemName  { font-size: 13px; color: #f0f0f0; }
#CartItemPrice { font-size: 13px; color: #FFC72C; }
#SmallBtn {
    background: rgba(255,255,255,0.1); border-radius: 8px;
    color: #fff; font-size: 14px; font-weight: 700; padding: 2px 8px;
}
#SmallBtn:hover { background: #DA020E; }
"""

# =============================================================================
# Floating "+1" animation label
# =============================================================================
class FloatingLabel(QLabel):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setStyleSheet("color:#FFC72C; font-size:22px; font-weight:900;")
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._anim = QPropertyAnimation(self, b"pos")
        self._anim.setDuration(900)
        self._anim.setEasingCurve(QEasingCurve.OutQuad)
        self._anim.finished.connect(self.deleteLater)

    def start(self, pos: QPoint):
        self.move(pos)
        self.show()
        self._anim.setStartValue(pos)
        self._anim.setEndValue(QPoint(pos.x(), pos.y() - 60))
        self._anim.start()

# =============================================================================
# Custom gesture cursor
# =============================================================================
class GestureCursor(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(44, 44)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.clicking  = False
        self.progress  = 0.0

    def set_clicking(self, v):  self.clicking = v;  self.update()
    def set_progress(self, v):  self.progress = v;  self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        # Outer glow
        p.setBrush(QColor(255,80,80,140) if self.clicking else QColor(80,180,255,140))
        p.drawEllipse(0, 0, 44, 44)
        # Inner dot
        p.setBrush(QColor(255,30,30,255) if self.clicking else QColor(30,140,255,255))
        p.drawEllipse(11, 11, 22, 22)
        # Dwell arc
        if self.progress > 0:
            pen = QPen(QColor(255,199,44), 4)
            p.setPen(pen); p.setBrush(Qt.NoBrush)
            p.drawArc(3, 3, 38, 38, 90*16, -int(self.progress*360*16))

# =============================================================================
# Single item card
# =============================================================================
class ItemCard(QFrame):
    add_requested = pyqtSignal(str, float, QPoint)

    def __init__(self, name, price, img_path):
        super().__init__()
        self.setObjectName("ItemCard")
        self.name  = name
        self.price = price
        self.setFixedSize(175, 220)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(18); shadow.setColor(QColor(0,0,0,60)); shadow.setOffset(0,4)
        self.setGraphicsEffect(shadow)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(4)

        # Food image
        img_lbl = QLabel()
        img_lbl.setAlignment(Qt.AlignCenter)
        px = QPixmap(img_path)
        if not px.isNull():
            px = px.scaled(130, 110, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        else:
            # Fallback: coloured placeholder
            px = QPixmap(130, 110); px.fill(QColor(60,30,0))
        img_lbl.setPixmap(px)
        lay.addWidget(img_lbl)

        name_lbl = QLabel(name)
        name_lbl.setObjectName("ItemName")
        name_lbl.setAlignment(Qt.AlignCenter)
        name_lbl.setWordWrap(True)
        lay.addWidget(name_lbl)

        price_lbl = QLabel(f"₹{price:.0f}")
        price_lbl.setObjectName("ItemPrice")
        price_lbl.setAlignment(Qt.AlignCenter)
        lay.addWidget(price_lbl)

        btn = QPushButton("+ Add")
        btn.setObjectName("AddBtn")
        btn.setCursor(Qt.PointingHandCursor)
        btn.clicked.connect(self._on_add)
        lay.addWidget(btn)

    def _on_add(self):
        gpos = self.mapToGlobal(self.rect().center())
        self.add_requested.emit(self.name, self.price, gpos)

# =============================================================================
# Cart row
# =============================================================================
class CartRow(QWidget):
    removed          = pyqtSignal(str, float, int)   # name, price, qty_removed
    qty_changed      = pyqtSignal()

    def __init__(self, name, price):
        super().__init__()
        self.name  = name
        self.price = price
        self.qty   = 1
        self.setObjectName("CartRow")

        h = QHBoxLayout(self)
        h.setContentsMargins(0, 4, 0, 4)

        self._name_lbl = QLabel(name)
        self._name_lbl.setObjectName("CartItemName")
        self._name_lbl.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        h.addWidget(self._name_lbl)

        self._price_lbl = QLabel(f"₹{price:.0f}")
        self._price_lbl.setObjectName("CartItemPrice")
        h.addWidget(self._price_lbl)

        minus = QPushButton("−"); minus.setObjectName("SmallBtn"); minus.setFixedSize(26,26)
        minus.clicked.connect(self._decrease)
        h.addWidget(minus)

        self._qty_lbl = QLabel("1"); self._qty_lbl.setAlignment(Qt.AlignCenter)
        self._qty_lbl.setFixedWidth(22)
        self._qty_lbl.setStyleSheet("color:#fff; font-weight:700; font-size:13px;")
        h.addWidget(self._qty_lbl)

        plus = QPushButton("+"); plus.setObjectName("SmallBtn"); plus.setFixedSize(26,26)
        plus.clicked.connect(self._increase)
        h.addWidget(plus)

        rm = QPushButton("✕"); rm.setObjectName("SmallBtn"); rm.setFixedSize(26,26)
        rm.clicked.connect(self._remove)
        h.addWidget(rm)

    def _increase(self):
        self.qty += 1
        self._qty_lbl.setText(str(self.qty))
        self._update_price()
        self.qty_changed.emit()

    def _decrease(self):
        if self.qty > 1:
            self.qty -= 1
            self._qty_lbl.setText(str(self.qty))
            self._update_price()
            self.qty_changed.emit()
        else:
            self._remove()

    def _update_price(self):
        self._price_lbl.setText(f"₹{self.price * self.qty:.0f}")

    def _remove(self):
        self.removed.emit(self.name, self.price, self.qty)
        self.setParent(None)

# =============================================================================
# Main Kiosk Window
# =============================================================================
class KioskUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("McDonald's Touchless Kiosk")
        self.setStyleSheet(STYLESHEET)
        self.showFullScreen()

        self._cart   = {}    # name -> CartRow
        self._total  = 0.0
        self._active_cat = "All"

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self._build_home()
        self._build_menu()
        self._build_payment()
        self._build_status()

        self._cursor = GestureCursor(self)
        self._cursor.hide()

    # ── Screen builders ───────────────────────────────────────────────────────

    def _build_home(self):
        w = QWidget(); w.setObjectName("HomeScreen")
        lay = QVBoxLayout(w); lay.setAlignment(Qt.AlignCenter)

        logo = QLabel("M"); logo.setObjectName("HomeTitle"); logo.setAlignment(Qt.AlignCenter)
        sub  = QLabel("McDonald's Touchless Kiosk"); sub.setObjectName("HomeSub"); sub.setAlignment(Qt.AlignCenter)
        btn  = QPushButton("👆  Tap to Start Order")
        btn.setObjectName("StartBtn"); btn.setCursor(Qt.PointingHandCursor)
        btn.setFixedWidth(380)
        btn.clicked.connect(lambda: self.stack.setCurrentWidget(self._menu_w))

        lay.addStretch()
        lay.addWidget(logo)
        lay.addSpacing(10)
        lay.addWidget(sub)
        lay.addSpacing(40)
        lay.addWidget(btn, alignment=Qt.AlignCenter)
        lay.addStretch()

        self.stack.addWidget(w)

    def _build_menu(self):
        self._menu_w = QWidget()
        root = QHBoxLayout(self._menu_w)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── LEFT: Cart panel ─────────────────────────────────────────────────
        side = QFrame(); side.setObjectName("SidePanel"); side.setFixedWidth(310)
        sv   = QVBoxLayout(side); sv.setContentsMargins(16,16,16,16); sv.setSpacing(8)

        logo_lbl = QLabel("🍔 McDonald's"); logo_lbl.setObjectName("Logo")
        logo_lbl.setAlignment(Qt.AlignCenter)
        sv.addWidget(logo_lbl)

        ct = QLabel("🛒 Your Order"); ct.setObjectName("CartTitle")
        sv.addWidget(ct)

        # Scrollable cart items
        scroll = QScrollArea(); scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background:transparent; border:none;")
        self._cart_inner = QWidget()
        self._cart_inner.setStyleSheet("background:transparent;")
        self._cart_lay   = QVBoxLayout(self._cart_inner)
        self._cart_lay.setAlignment(Qt.AlignTop); self._cart_lay.setSpacing(2)
        scroll.setWidget(self._cart_inner)
        sv.addWidget(scroll, stretch=1)

        self._total_lbl = QLabel("Total:  ₹0"); self._total_lbl.setObjectName("TotalBox")
        self._total_lbl.setAlignment(Qt.AlignCenter)
        sv.addWidget(self._total_lbl)

        self._checkout_btn = QPushButton("✅  Checkout")
        self._checkout_btn.setObjectName("CheckoutBtn")
        self._checkout_btn.setCursor(Qt.PointingHandCursor)
        self._checkout_btn.clicked.connect(self._go_payment)
        sv.addWidget(self._checkout_btn)

        root.addWidget(side)

        # ── RIGHT: Menu grid ──────────────────────────────────────────────────
        right = QWidget()
        rv    = QVBoxLayout(right); rv.setContentsMargins(20,14,20,14); rv.setSpacing(10)

        # Header + search
        hdr_row = QHBoxLayout()
        hdr = QLabel("Choose Your Order")
        hdr.setStyleSheet("font-size:26px; font-weight:900; color:#FFC72C; letter-spacing:1px;")
        hdr_row.addWidget(hdr)
        hdr_row.addStretch()
        self._search = QLineEdit(); self._search.setPlaceholderText("🔍  Search...")
        self._search.setFixedWidth(220)
        self._search.textChanged.connect(self._refresh_grid)
        hdr_row.addWidget(self._search)
        rv.addLayout(hdr_row)

        # Category buttons
        cat_row = QHBoxLayout(); cat_row.setSpacing(8)
        self._cat_btns = []
        for cat in CATEGORIES:
            b = QPushButton(cat); b.setObjectName("CatBtn"); b.setCheckable(True)
            b.setFixedHeight(36)
            if cat == "All": b.setChecked(True)
            b.clicked.connect(lambda _, c=cat, btn=b: self._set_cat(c, btn))
            cat_row.addWidget(b); self._cat_btns.append(b)
        cat_row.addStretch()
        rv.addLayout(cat_row)

        # Scrollable menu grid
        self._grid_w   = QWidget()
        self._grid_w.setStyleSheet("background:transparent;")
        self._grid_lay = QGridLayout(self._grid_w)
        self._grid_lay.setSpacing(12)
        self._grid_lay.setAlignment(Qt.AlignTop | Qt.AlignLeft)

        self._menu_scroll = QScrollArea()
        self._menu_scroll.setWidgetResizable(True)
        self._menu_scroll.setWidget(self._grid_w)
        self._menu_scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            "QScrollBar:vertical { background: rgba(255,255,255,0.04);"
            " width: 6px; border-radius: 3px; }"
            "QScrollBar::handle:vertical { background: #FFC72C; border-radius: 3px; }"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }"
        )
        self._menu_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        rv.addWidget(self._menu_scroll, stretch=1)

        root.addWidget(right, stretch=1)

        self._refresh_grid()
        self.stack.addWidget(self._menu_w)

    def _build_payment(self):
        self._pay_w = QWidget()
        lay = QVBoxLayout(self._pay_w); lay.setAlignment(Qt.AlignCenter)

        title = QLabel("Payment"); title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size:42px; font-weight:900; color:#FFC72C;")

        self._pay_sum = QLabel()
        self._pay_sum.setAlignment(Qt.AlignCenter)
        self._pay_sum.setStyleSheet("font-size:26px; color:#f0f0f0; margin:20px;")

        btn_row = QHBoxLayout(); btn_row.setSpacing(40); btn_row.setAlignment(Qt.AlignCenter)
        for label in ["💳  Pay by Card", "📱  Pay by UPI"]:
            b = QPushButton(label)
            b.setStyleSheet("font-size:20px; padding:24px 40px; background:rgba(255,255,255,0.1);"
                            "border-radius:16px; color:#fff;")
            b.clicked.connect(self._process_pay)
            btn_row.addWidget(b)

        cancel = QPushButton("← Back")
        cancel.setStyleSheet("font-size:16px; padding:12px 30px; max-width:180px;")
        cancel.clicked.connect(lambda: self.stack.setCurrentWidget(self._menu_w))

        lay.addStretch()
        lay.addWidget(title)
        lay.addWidget(self._pay_sum)
        lay.addLayout(btn_row)
        lay.addSpacing(30)
        lay.addWidget(cancel, alignment=Qt.AlignCenter)
        lay.addStretch()
        self.stack.addWidget(self._pay_w)

    def _build_status(self):
        self._status_w = QWidget()
        lay = QVBoxLayout(self._status_w); lay.setAlignment(Qt.AlignCenter)

        self._status_lbl = QLabel("⏳  Processing...")
        self._status_lbl.setAlignment(Qt.AlignCenter)
        self._status_lbl.setStyleSheet("font-size:48px; font-weight:900; color:#FFC72C;")

        self._order_lbl = QLabel()
        self._order_lbl.setAlignment(Qt.AlignCenter)
        self._order_lbl.setStyleSheet("font-size:64px; font-weight:900; color:#ffffff;")
        self._order_lbl.hide()

        lay.addStretch()
        lay.addWidget(self._status_lbl)
        lay.addWidget(self._order_lbl)
        lay.addStretch()
        self.stack.addWidget(self._status_w)

    # ── Grid refresh ──────────────────────────────────────────────────────────

    def _refresh_grid(self, *_):
        # Clear grid
        while self._grid_lay.count():
            item = self._grid_lay.takeAt(0)
            if item.widget(): item.widget().setParent(None)

        search = self._search.text().lower() if hasattr(self, '_search') else ""
        row = col = 0
        COLS = 4          # 4 columns → 9 main items fill ~3 rows (visible area)
                          # Beverages section header + items land below the fold

        last_cat_shown = None

        for name, price, img, cat in ALL_ITEMS:
            if self._active_cat != "All" and cat != self._active_cat:
                continue
            if search and search not in name.lower():
                continue

            # ── Insert a section divider when Beverages start ──────────
            if cat == "Beverages" and last_cat_shown != "Beverages":
                # Flush current row first
                if col != 0:
                    col = 0; row += 1

                # Full-width section header spanning all columns
                hdr = QLabel("🥤  BEVERAGES  —  Scroll down for more!")
                hdr.setStyleSheet(
                    "color:#FFC72C; font-size:16px; font-weight:900;"
                    "background:rgba(255,199,44,0.12);"
                    "border:1px solid rgba(255,199,44,0.4);"
                    "border-radius:10px; padding:8px 16px;"
                )
                hdr.setAlignment(Qt.AlignCenter)
                self._grid_lay.addWidget(hdr, row, 0, 1, COLS)
                row += 1

            last_cat_shown = cat
            card = ItemCard(name, price, img)
            card.add_requested.connect(self._add_to_cart)
            self._grid_lay.addWidget(card, row, col)
            col += 1
            if col >= COLS:
                col = 0; row += 1

    def _set_cat(self, cat, btn):
        for b in self._cat_btns: b.setChecked(False)
        btn.setChecked(True)
        self._active_cat = cat
        self._refresh_grid()

    # ── Cart logic ────────────────────────────────────────────────────────────

    def _add_to_cart(self, name, price, gpos):
        # Floating label
        lpos = self.mapFromGlobal(gpos)
        fl = FloatingLabel("+1", self); fl.start(lpos)

        if name in self._cart:
            self._cart[name]._increase()
        else:
            row = CartRow(name, price)
            row.removed.connect(self._remove_from_cart)
            row.qty_changed.connect(self._recalc)
            self._cart_lay.addWidget(row)
            self._cart[name] = row

        self._recalc()

    def _remove_from_cart(self, name, price, qty):
        if name in self._cart: del self._cart[name]
        self._recalc()

    def _recalc(self):
        total = sum(r.price * r.qty for r in self._cart.values())
        self._total = total
        self._total_lbl.setText(f"Total:  ₹{total:.0f}")

    # ── Payment flow ──────────────────────────────────────────────────────────

    def _go_payment(self):
        if self._total == 0: return
        self._pay_sum.setText(f"Amount Due:  ₹{self._total:.0f}")
        self.stack.setCurrentWidget(self._pay_w)

    def _process_pay(self):
        self.stack.setCurrentWidget(self._status_w)
        self._status_lbl.setText("⏳  Processing Payment...")
        self._order_lbl.hide()
        QTimer.singleShot(2500, self._confirm_order)

    def _confirm_order(self):
        num = random.randint(100, 999)
        self._status_lbl.setText("✅  Order Confirmed!")
        self._order_lbl.setText(f"Order #{num}")
        self._order_lbl.show()
        QTimer.singleShot(4000, self._reset)

    def _reset(self):
        for row in list(self._cart.values()): row.setParent(None)
        self._cart.clear(); self._recalc()
        self._status_lbl.setText("⏳  Processing...")
        self._order_lbl.hide()
        self.stack.setCurrentIndex(0)

    # ── Key / Cursor slots ────────────────────────────────────────────────────

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape: self.close()

    def update_cursor(self, x, y):
        self._cursor.show()
        self._cursor.move(x - 22, y - 22)
        self._cursor.raise_()

    def set_cursor_click(self, v):    self._cursor.set_clicking(v)
    def set_cursor_progress(self, v): self._cursor.set_progress(v)

    def scroll_menu(self, direction: int):
        """direction: +1 = scroll UP (thumbs up), -1 = scroll DOWN (thumbs down)."""
        bar = self._menu_scroll.verticalScrollBar()
        # 200px per scroll tick feels natural
        bar.setValue(bar.value() - direction * 80)


# =============================================================================
# Standalone test
# =============================================================================
if __name__ == '__main__':
    app = QApplication(sys.argv)
    w = KioskUI()
    w.show()
    sys.exit(app.exec_())
