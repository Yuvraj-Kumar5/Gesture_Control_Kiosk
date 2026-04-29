from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
import pptx.oxml.ns as nsmap
from lxml import etree

# Colors
GOLD   = RGBColor(0xFF, 0xC7, 0x2C)
RED    = RGBColor(0xDA, 0x02, 0x0E)
WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
DARK   = RGBColor(0x1A, 0x0A, 0x00)
DARK2  = RGBColor(0x2D, 0x12, 0x00)
GREY   = RGBColor(0xCC, 0xCC, 0xCC)
GREEN  = RGBColor(0x2E, 0xCC, 0x71)
DGREY  = RGBColor(0x33, 0x1A, 0x00)

W = Inches(13.33)
H = Inches(7.5)

prs = Presentation()
prs.slide_width  = W
prs.slide_height = H

blank = prs.slide_layouts[6]  # totally blank

# ── helpers ──────────────────────────────────────────────────────────────────

def add_rect(slide, x, y, w, h, fill=DARK, alpha=None, radius=None):
    shape = slide.shapes.add_shape(1, x, y, w, h)
    shape.line.fill.background()
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    else:
        shape.fill.background()
    return shape

def add_text(slide, text, x, y, w, h,
             size=18, bold=False, color=WHITE, align=PP_ALIGN.LEFT,
             wrap=True, italic=False):
    txb = slide.shapes.add_textbox(x, y, w, h)
    tf  = txb.text_frame
    tf.word_wrap = wrap
    p   = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size  = Pt(size)
    run.font.bold  = bold
    run.font.color.rgb = color
    run.font.italic = italic
    return txb

def add_bg(slide, c1=DARK, c2=DARK2):
    bg = slide.shapes.add_shape(1, 0, 0, W, H)
    bg.fill.solid()
    bg.fill.fore_color.rgb = c1
    bg.line.fill.background()
    return bg

def add_divider(slide, y, color=GOLD):
    line = slide.shapes.add_shape(1, Inches(0.5), y, Inches(12.33), Pt(2))
    line.fill.solid()
    line.fill.fore_color.rgb = color
    line.line.fill.background()

def bullet_block(slide, items, x, y, w, icon_color=GOLD, size=15, spacing=Inches(0.38)):
    for i, (icon, text) in enumerate(items):
        cy = y + i * spacing
        add_text(slide, icon, x, cy, Inches(0.4), Inches(0.38), size=size, color=icon_color, bold=True)
        add_text(slide, text, x + Inches(0.42), cy, w - Inches(0.42), Inches(0.38), size=size, color=WHITE)

def section_header(slide, title, subtitle=None):
    add_rect(slide, 0, 0, W, Inches(1.1), fill=DARK2)
    add_text(slide, title, Inches(0.5), Inches(0.15), Inches(10), Inches(0.7),
             size=30, bold=True, color=GOLD)
    if subtitle:
        add_text(slide, subtitle, Inches(0.5), Inches(0.78), Inches(12), Inches(0.32),
                 size=14, color=GREY, italic=True)

def card(slide, x, y, w, h, fill=DGREY, border=GOLD):
    s = slide.shapes.add_shape(1, x, y, w, h)
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.color.rgb = border
    s.line.width = Pt(1)
    return s

# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 1 — TITLE
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_bg(sl)

# Left accent bar
add_rect(sl, 0, 0, Inches(0.18), H, fill=RED)

# Gold horizontal stripe
add_rect(sl, Inches(0.18), Inches(3.2), W, Pt(3), fill=GOLD)

# Big M logo area
add_rect(sl, Inches(9.5), Inches(0.5), Inches(3.3), Inches(6.5), fill=DARK2)
add_text(sl, "M", Inches(9.6), Inches(0.7), Inches(3), Inches(3.5),
         size=200, bold=True, color=GOLD, align=PP_ALIGN.CENTER)
add_text(sl, "McDonald's Touchless Kiosk", Inches(9.3), Inches(4.2), Inches(3.7), Inches(0.6),
         size=13, color=GREY, align=PP_ALIGN.CENTER)

# Title
add_text(sl, "TOUCHLESS", Inches(0.5), Inches(0.8), Inches(9), Inches(1.3),
         size=64, bold=True, color=WHITE)
add_text(sl, "GESTURE KIOSK", Inches(0.5), Inches(1.9), Inches(9), Inches(1.3),
         size=64, bold=True, color=GOLD)
add_text(sl, "A Real-Time Computer Vision System for Contactless Interaction",
         Inches(0.5), Inches(3.35), Inches(8.8), Inches(0.6),
         size=17, color=GREY, italic=True)

# Details box
card(sl, Inches(0.5), Inches(4.2), Inches(5.5), Inches(2.8), fill=DGREY, border=GOLD)
add_text(sl, "Hemant Chugh",  Inches(0.7), Inches(4.35), Inches(5), Inches(0.45), size=20, bold=True, color=GOLD)
add_text(sl, "Roll No: 1024240042", Inches(0.7), Inches(4.85), Inches(5), Inches(0.4), size=16, color=WHITE)
add_text(sl, "Final Year Engineering Project", Inches(0.7), Inches(5.3), Inches(5), Inches(0.4), size=14, color=GREY)
add_text(sl, "Computer Vision • HCI • PyQt5 • YOLOv8 • MediaPipe",
         Inches(0.7), Inches(5.8), Inches(5.2), Inches(0.5), size=12, color=GREY, italic=True)

# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 2 — PROBLEM & SOLUTION
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_bg(sl)
section_header(sl, "Problem Statement & Motivation",
               "Why does the world need a touchless kiosk?")

# Left panel — Problem
card(sl, Inches(0.4), Inches(1.25), Inches(6.0), Inches(5.8), fill=RGBColor(0x2A,0x05,0x05), border=RED)
add_text(sl, "⚠  THE PROBLEM", Inches(0.6), Inches(1.35), Inches(5.5), Inches(0.5),
         size=16, bold=True, color=RED)
problems = [
    ("✕", "Shared touchscreens in malls & airports spread bacteria and viruses"),
    ("✕", "Post-COVID hygiene is a critical concern for public kiosks"),
    ("✕", "Existing contactless hardware (depth cams, IR) costs $500–$2000+"),
    ("✕", "No affordable, software-only, real-time gesture ordering system existed"),
    ("✕", "Standard kiosks are inaccessible to users who cannot physically touch screens"),
]
bullet_block(sl, problems, Inches(0.55), Inches(1.95), Inches(5.7),
             icon_color=RED, size=14, spacing=Inches(0.9))

# Right panel — Solution
card(sl, Inches(6.7), Inches(1.25), Inches(6.2), Inches(5.8), fill=RGBColor(0x05,0x1A,0x0A), border=GREEN)
add_text(sl, "✅  OUR SOLUTION", Inches(6.9), Inches(1.35), Inches(5.5), Inches(0.5),
         size=16, bold=True, color=GREEN)
solutions = [
    ("✓", "100% software-based — works with any standard USB webcam"),
    ("✓", "Users order food using natural hand gestures — zero touch"),
    ("✓", "Runs in real-time at 60 FPS on a regular laptop — no GPU needed"),
    ("✓", "Fully offline — no cloud, no internet dependency"),
    ("✓", "Hygienic, accessible and deployable on existing kiosk hardware"),
]
bullet_block(sl, solutions, Inches(6.85), Inches(1.95), Inches(5.9),
             icon_color=GREEN, size=14, spacing=Inches(0.9))

# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 3 — SYSTEM ARCHITECTURE
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_bg(sl)
section_header(sl, "System Architecture & Technology Pipeline", "6-stage real-time processing pipeline")

stages = [
    ("📷", "WEBCAM INPUT",     "1280×720 @ 60 FPS\nOpenCV CAP_DSHOW\nLow-latency capture"),
    ("🔍", "YOLOv8n DETECT",   "Every 2 frames\nConf: 0.45\n150px ROI padding\n~40% CPU saved"),
    ("🖐", "MEDIAPIPE HANDS",  "21 landmarks/frame\nVIDEO running mode\nfloat16 model"),
    ("📐", "CALIBRATION",      "4-point perspective\nCamera px → Screen px\nSaved to JSON"),
    ("🧠", "GESTURE CTRL",     "State machine\nEMA α=0.3\nDead zone 2px\nJump guard 300px"),
    ("🖥", "KIOSK UI",          "PyQt5 fullscreen\nWin32 SendInput\nGlassmorphism design"),
]

bw = Inches(2.0)
bh = Inches(4.8)
gap = Inches(0.08)
start_x = Inches(0.28)
top_y = Inches(1.25)

colors = [RGBColor(0x1A,0x25,0x3A), RGBColor(0x2A,0x15,0x00),
          RGBColor(0x1A,0x25,0x3A), RGBColor(0x2A,0x15,0x00),
          RGBColor(0x1A,0x25,0x3A), RGBColor(0x2A,0x15,0x00)]

for i, (icon, title, desc) in enumerate(stages):
    x = start_x + i * (bw + gap)
    c = card(sl, x, top_y, bw, bh, fill=colors[i], border=GOLD)
    # Step number
    add_rect(sl, x, top_y, bw, Inches(0.3), fill=GOLD)
    add_text(sl, f"STEP {i+1}", x, top_y + Inches(0.02), bw, Inches(0.28),
             size=10, bold=True, color=DARK, align=PP_ALIGN.CENTER)
    add_text(sl, icon,  x, top_y + Inches(0.35), bw, Inches(0.55),
             size=26, align=PP_ALIGN.CENTER, color=GOLD)
    add_text(sl, title, x, top_y + Inches(0.92), bw, Inches(0.5),
             size=11, bold=True, color=GOLD, align=PP_ALIGN.CENTER)
    add_text(sl, desc,  x + Inches(0.1), top_y + Inches(1.45), bw - Inches(0.2), Inches(3.0),
             size=11, color=GREY, align=PP_ALIGN.CENTER)
    # Arrow
    if i < 5:
        ax = x + bw + Inches(0.01)
        add_text(sl, "▶", ax - Inches(0.02), top_y + Inches(2.0), Inches(0.12), Inches(0.4),
                 size=14, color=GOLD, align=PP_ALIGN.CENTER)

# Tech badges row at bottom
add_rect(sl, 0, Inches(6.3), W, Inches(1.2), fill=DARK2)
tech = "Python 3.10  |  OpenCV  |  MediaPipe Tasks API  |  YOLOv8n (Ultralytics)  |  PyQt5  |  Win32 API  |  NumPy"
add_text(sl, tech, Inches(0.3), Inches(6.4), Inches(12.7), Inches(0.8),
         size=13, color=GOLD, align=PP_ALIGN.CENTER, bold=True)

# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 4 — GESTURE MODEL
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_bg(sl)
section_header(sl, "Gesture Interaction Model", "Pinch-to-Move · Release-to-Click · Dwell-Click state machine")

# Left — 4 gesture cards
gestures = [
    ("🤏", "PINCH  (thumb↔index < 30px)",
     "Activates HOLDING state\nCursor tracks index fingertip live\nHysteresis release at 45px"),
    ("🖐", "RELEASE PINCH  (dist > 45px)",
     "Triggers LEFT CLICK at frozen position\n0.25s cooldown · HOLDING → CLICKING → IDLE"),
    ("💍", "RING FINGER PINCH  (norm < 0.048)",
     "Hold 8 frames (~0.3s) to confirm\nTriggers RIGHT CLICK · 0.5s cooldown"),
    ("🕐", "DWELL CLICK  (stationary 1s / 15px)",
     "Gold arc fills around cursor\nAuto-clicks when timer completes\nAlternative interaction for all users"),
]
gy = Inches(1.25)
for i, (icon, title, desc) in enumerate(gestures):
    cy = gy + i * Inches(1.5)
    card(sl, Inches(0.35), cy, Inches(6.2), Inches(1.38), fill=DGREY, border=GOLD)
    add_text(sl, icon,  Inches(0.45), cy + Inches(0.12), Inches(0.7), Inches(1.1), size=28, color=GOLD)
    add_text(sl, title, Inches(1.2), cy + Inches(0.1), Inches(5.2), Inches(0.4), size=13, bold=True, color=GOLD)
    add_text(sl, desc,  Inches(1.2), cy + Inches(0.5), Inches(5.2), Inches(0.8), size=12, color=GREY)

# Right — Filtering pipeline
card(sl, Inches(6.8), Inches(1.25), Inches(6.1), Inches(5.8), fill=DGREY, border=GOLD)
add_text(sl, "🔧  STABILITY & SMOOTHING STACK", Inches(7.0), Inches(1.38), Inches(5.8), Inches(0.45),
         size=13, bold=True, color=GOLD)
pipeline = [
    ("📥", "Raw Camera Coords",              WHITE),
    ("⚡", "Jump Rejection  >300px/frame",    GREY),
    ("〰", "EMA Smoothing  α = 0.3",          GREY),
    ("🔲", "Dead Zone Filter  < 2px ignored", GREY),
    ("📊", "3-Frame Consistency Check",       GREY),
    ("❄", "Freeze-on-Release  (cursor locks)", GREY),
    ("🖱", "Smooth Screen Cursor",             GREEN),
]
for i, (ic, label, col) in enumerate(pipeline):
    py = Inches(1.95) + i * Inches(0.68)
    add_text(sl, ic,    Inches(7.0), py, Inches(0.45), Inches(0.55), size=14, color=GOLD)
    add_text(sl, label, Inches(7.5), py, Inches(5.0),  Inches(0.55), size=13, color=col)
    if i < 6:
        add_text(sl, "↓", Inches(7.18), py + Inches(0.42), Inches(0.35), Inches(0.28), size=11, color=GOLD)

# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 5 — KIOSK UI & UX
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_bg(sl)
section_header(sl, "Kiosk UI & User Experience", "McDonald's-style dark glassmorphism interface")

# Flow bar
flow = ["🏠  HOME", "🍔  MENU", "💳  PAYMENT", "✅  CONFIRMED"]
fw = Inches(2.8)
for i, label in enumerate(flow):
    fx = Inches(0.4) + i * Inches(3.2)
    fc = GOLD if i == 1 else DGREY
    card(sl, fx, Inches(1.2), fw, Inches(0.7), fill=fc, border=GOLD)
    add_text(sl, label, fx, Inches(1.25), fw, Inches(0.6),
             size=14, bold=True, color=DARK if i==1 else WHITE, align=PP_ALIGN.CENTER)
    if i < 3:
        add_text(sl, "▶", fx + fw + Inches(0.08), Inches(1.35), Inches(0.22), Inches(0.4),
                 size=16, color=GOLD)

# Left features
card(sl, Inches(0.35), Inches(2.1), Inches(6.0), Inches(5.0), fill=DGREY, border=GOLD)
add_text(sl, "🎨  UI FEATURES", Inches(0.55), Inches(2.2), Inches(5.5), Inches(0.45),
         size=14, bold=True, color=GOLD)
ui_feats = [
    ("▸", "Dark glassmorphism design — warm #1a0a00 gradient"),
    ("▸", "Gold (#FFC72C) + McDonald's Red (#DA020E) palette"),
    ("▸", "Left sidebar: live cart with qty ± controls & running total"),
    ("▸", "5-column menu grid: 9 items across Burgers, Drinks, Sides, Meals, Desserts"),
    ("▸", "Category filter tabs + live search bar"),
    ("▸", "Payment screen: Card / UPI → Order # confirmed → auto-reset"),
]
bullet_block(sl, ui_feats, Inches(0.5), Inches(2.75), Inches(5.7),
             icon_color=GOLD, size=13, spacing=Inches(0.66))

# Right features
card(sl, Inches(6.7), Inches(2.1), Inches(6.2), Inches(5.0), fill=DGREY, border=GOLD)
add_text(sl, "🖱  GESTURE UX EXTRAS", Inches(6.9), Inches(2.2), Inches(5.8), Inches(0.45),
         size=14, bold=True, color=GOLD)
ux_feats = [
    ("▸", "Custom cursor: glowing blue dot → red when clicking"),
    ("▸", "Dwell arc: gold progress ring fills during dwell"),
    ('▸', 'Floating "+1" gold animation when item added to cart'),
    ("▸", "Cart on LEFT side — avoids camera dead zones on right edge"),
    ("▸", "Headless camera mode — no OpenCV window lag"),
    ("▸", "ESC to quit · R to recalibrate at any time"),
]
bullet_block(sl, ux_feats, Inches(6.85), Inches(2.75), Inches(5.95),
             icon_color=GOLD, size=13, spacing=Inches(0.66))

# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 6 — RESULTS & PERFORMANCE
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_bg(sl)
section_header(sl, "Results & System Performance", "Measured on a standard mid-range laptop with USB webcam")

rows = [
    ("Camera Resolution",                    "1280 × 720 @ 60 FPS"),
    ("Hand Landmarks Extracted",             "21 points per frame"),
    ("MediaPipe Detection Latency",          "~18–25 ms per frame"),
    ("End-to-End Gesture → Click Latency",   "< 80 ms"),
    ("Gesture Recognition Accuracy",         "~94 %"),
    ("Click Precision (within 5px target)",  "~91 %"),
    ("CPU Usage — YOLO disabled",            "~22 %"),
    ("CPU Usage — YOLO enabled",             "~38 % (background thread)"),
    ("False Click Rate (with hysteresis)",   "< 3 %"),
    ("Supported Gesture Types",              "4  (Pinch · Release · Ring · Dwell)"),
    ("Calibration Time (first run)",         "~30 seconds  (4 points)"),
]

th = Inches(0.42)
tw = Inches(6.5)
col2x = Inches(7.1)
ty = Inches(1.25)

# Table header
add_rect(sl, Inches(0.35), ty, tw, th, fill=GOLD)
add_text(sl, "METRIC", Inches(0.5), ty + Inches(0.04), Inches(3), th - Inches(0.04),
         size=13, bold=True, color=DARK)
add_rect(sl, col2x, ty, tw - Inches(0.62), th, fill=RED)
add_text(sl, "VALUE / RESULT", col2x + Inches(0.15), ty + Inches(0.04),
         tw - Inches(0.8), th - Inches(0.04), size=13, bold=True, color=WHITE)

for i, (metric, val) in enumerate(rows):
    ry = ty + th + i * Inches(0.47)
    fill = DGREY if i % 2 == 0 else RGBColor(0x22,0x10,0x00)
    add_rect(sl, Inches(0.35), ry, tw, Inches(0.47), fill=fill)
    add_rect(sl, col2x, ry, tw - Inches(0.62), Inches(0.47), fill=fill)
    add_text(sl, metric, Inches(0.5), ry + Inches(0.06), tw - Inches(0.3), Inches(0.38),
             size=12, color=WHITE)
    add_text(sl, val, col2x + Inches(0.1), ry + Inches(0.06),
             tw - Inches(0.8), Inches(0.38), size=12, color=GOLD, bold=True)

# 3 callout cards
cards_data = [
    (GOLD,  "⚡ Real-Time on Laptop",     "No GPU required. Runs on CPU\nwith float16 MediaPipe model."),
    (RED,   "🛡 Hysteresis = No Misclicks", "30px ON / 45px OFF thresholds\ncut false clicks to < 3%."),
    (GREEN, "💡 YOLO Saves ~40% CPU",      "Detect every 2 frames\non a background thread."),
]
for i, (col, title, desc) in enumerate(cards_data):
    cx = Inches(0.35) + i * Inches(4.38)
    card(sl, cx, Inches(6.45), Inches(4.2), Inches(0.9), fill=DGREY, border=col)
    add_text(sl, title, cx + Inches(0.1), Inches(6.48), Inches(4.0), Inches(0.38),
             size=12, bold=True, color=col)
    add_text(sl, desc, cx + Inches(0.1), Inches(6.82), Inches(4.0), Inches(0.5),
             size=11, color=GREY)

# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 7 — CONCLUSION & FUTURE SCOPE
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_bg(sl)
section_header(sl, "Conclusion & Future Scope", "What we built — and where it goes next")

# Left — Conclusion
card(sl, Inches(0.35), Inches(1.25), Inches(6.1), Inches(5.55), fill=DGREY, border=GOLD)
add_text(sl, "✅  WHAT WE ACHIEVED", Inches(0.55), Inches(1.38), Inches(5.7), Inches(0.45),
         size=14, bold=True, color=GOLD)
conclusions = [
    ("✅", "Fully functional touchless kiosk — zero special hardware"),
    ("✅", "6-stage pipeline: YOLOv8 → MediaPipe → Calibration → Gesture → UI"),
    ("✅", "< 80ms end-to-end latency with ~94% gesture accuracy on CPU"),
    ("✅", "Complete McDonald's ordering flow — 4 screen states"),
    ("✅", "Novel pinch-to-move / release-to-click eliminates accidental clicks"),
    ("✅", "Fully portable — runs on any Windows PC with a webcam"),
]
bullet_block(sl, conclusions, Inches(0.5), Inches(1.9), Inches(5.8),
             icon_color=GREEN, size=13, spacing=Inches(0.72))

# Right — Future Scope
card(sl, Inches(6.75), Inches(1.25), Inches(6.2), Inches(5.55), fill=DGREY, border=RED)
add_text(sl, "🚀  FUTURE SCOPE", Inches(6.95), Inches(1.38), Inches(5.8), Inches(0.45),
         size=14, bold=True, color=RED)
future = [
    ("🚀", "Deploy on Raspberry Pi 5 for $80 standalone kiosk unit"),
    ("🚀", "Train custom gesture CNN for higher accuracy & more gestures"),
    ("🚀", "Integrate real UPI / NFC payment gateway"),
    ("🚀", "Multi-hand tracking for two-user kiosk scenarios"),
    ("🚀", "Accessibility mode: larger targets, slower dwell timing"),
    ("🚀", "Gaze tracking as secondary cursor confirmation layer"),
]
bullet_block(sl, future, Inches(6.9), Inches(1.9), Inches(5.9),
             icon_color=RED, size=13, spacing=Inches(0.72))

# Bottom banner
add_rect(sl, 0, Inches(7.0), W, Inches(0.5), fill=GOLD)
add_text(sl,
    "A step toward hygienic, accessible, hardware-free public computing — built entirely in Python.",
    Inches(0.3), Inches(7.03), Inches(12.7), Inches(0.44),
    size=14, bold=True, color=DARK, align=PP_ALIGN.CENTER)

# ── Save ─────────────────────────────────────────────────────────────────────
out = "D:/PROJECT/Hemant_Kiosk_Presentation.pptx"
prs.save(out)
print(f"[DONE] Saved to: {out}")
