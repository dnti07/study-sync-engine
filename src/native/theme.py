"""Native widgets and original vector artwork. No browser surface."""

from pathlib import Path

from PySide6.QtCore import QPointF as P
from PySide6.QtCore import QRectF as R
from PySide6.QtCore import Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QIcon,
    QPainter,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

INK = "#f4f0e5"
GOLD = "#ecc78b"
MUTED = "#afc5ba"
MINT = "#8ad9c3"
PANEL = "#182b26"
DIM = "#8496a8"

STYLE = """
QWidget {color:#f4f0e5; background:transparent; outline:0;}
QMainWindow, QDialog, QMessageBox, QWidget#page {background:#101b19;}
QWidget#side { background:#10211d; border-right:1px solid #263d36; }
QFrame#panel {background:#182b26;border:1px solid #30483c;border-radius:17px;}
QFrame#rule {background:#334b41;max-height:1px;min-height:1px;}
QFrame#tag {background:#213039;border-radius:8px;}
QPushButton {border:1px solid #425b4d;background:#1c342b;border-radius:9px;color:#e9eef2;padding:10px 15px;text-align:center;}
QPushButton:hover {border-color:#caa974;background:#263f34;}
QPushButton:pressed {background:#324252;}
QPushButton#gold {background:#ecc78b;border:1px solid #ecc78b;color:#16202b;font-weight:600;}
QPushButton#gold:hover {background:#ffdc9e;}
QPushButton#nav {padding:13px 12px;text-align:left;background:transparent;color:#b8c4d2;border:1px solid transparent;}
QPushButton#nav:checked {color:#f6d79f;background:#2d3033;border-color:#584d3f;}
QPushButton#nav:hover {background:#203a31;}
QPushButton#link {padding:7px 2px;background:transparent;color:#ecc78b;text-align:left;border:1px solid transparent;}
QPushButton#link:hover {color:#ffebc4;}
QPushButton:disabled {background:#1a2633;color:#89929e;border:1px solid #34404a;}
QLineEdit,QPlainTextEdit,QComboBox,QDateEdit,QTimeEdit,QSpinBox {background:#10211d;color:#eef1f3;border:1px solid #40594a;border-radius:8px;padding:9px 10px;selection-background-color:#37597a;}
QComboBox QAbstractItemView, QAbstractItemView {color:#f2f2f2;background:#20392d;selection-background-color:#405b49;border:1px solid #445669;min-width:150px;padding:4px;}
QAbstractItemView::item {padding:6px;}
QPushButton:focus,QPushButton#nav:focus,QPushButton#link:focus,QPushButton#gold:focus,QLineEdit:focus,QComboBox:focus,QPlainTextEdit:focus,QSpinBox:focus,QDateEdit:focus,QTimeEdit:focus {border:1px solid #88d9c7;}
QRadioButton {padding:11px 13px;background:#10211d;border:1px solid #304052;border-radius:9px;spacing:10px;}
QRadioButton:checked {border-color:#e5be84;color:#f7d795;}
QRadioButton:focus {border-color:#88d9c7;}
QScrollArea {border:0px;}
QScrollBar:vertical {background:#13201d;width:8px;margin:0px;}
QScrollBar::handle:vertical {background:#40574c;min-height:32px;border-radius:4px;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0;}
QCalendarWidget QWidget {background:#1b293a;}
QCalendarWidget QToolButton {background:#223346; padding:8px;}
QToolTip {background:#1b293c;color:#fff1df;border:1px solid #4f6177;padding:6px;}
"""


def font(px=14, kind="Inter", strong=False, italic=False):
    f = QFont(kind)
    f.setPixelSize(px)
    f.setItalic(italic)
    if strong:
        f.setWeight(QFont.Weight.DemiBold)
    return f


def setup(app):
    app.setStyle("Fusion")
    for file in (Path(__file__).parent / "fonts").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(file))
    app.setFont(font())
    app.setStyleSheet(STYLE)
    app.setWindowIcon(symbol("logo", GOLD, 64))


def text(
    value,
    size=14,
    color=INK,
    *,
    strong=False,
    serif=False,
    mono=False,
    italic=False,
    wrap=False,
):
    label = QLabel()
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setText(str(value))
    label.setWordWrap(wrap)
    label.setFont(
        font(
            size,
            "Instrument Serif" if serif else "IBM Plex Mono" if mono else "Inter",
            strong,
            italic,
        )
    )
    label.setStyleSheet("color:" + color + ";")
    if wrap:
        label.setMinimumWidth(1)
        label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
    return label


def title(value, size=34, color=INK):
    return text(value, size, color, serif=True)


def eyebrow(value, color=GOLD):
    t = text(value.upper(), 11, color, mono=True)
    f = t.font()
    f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.3)
    t.setFont(f)
    return t


def btn(value, fn=None, kind="", key=""):
    b = QPushButton(value)
    b.setObjectName(kind)
    b.setProperty("key", key or value)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setAutoDefault(False)
    if fn is not None:
        b.clicked.connect(lambda _checked=False: fn())
    return b


def field(hint, limit=80):
    item = QLineEdit()
    item.setPlaceholderText(hint)
    item.setAccessibleName(hint)
    item.setMaxLength(limit)
    return item


def combo(items, name, index=0):
    c = QComboBox()
    c.setAccessibleName(name)
    c.setSizeAdjustPolicy(
        QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
    )
    c.setMinimumContentsLength(9)
    c.setMinimumWidth(110)
    for item in items:
        if isinstance(item, tuple):
            c.addItem(item[0], item[1])
        else:
            c.addItem(item, item)
    c.setCurrentIndex(index)
    return c


def box(vertical=True, space=10, pad=0, kind=""):
    item = QFrame()
    item.setObjectName(kind)
    layout = (QVBoxLayout if vertical else QHBoxLayout)(item)
    layout.setContentsMargins(pad, pad, pad, pad)
    layout.setSpacing(space)
    return item


def panel(space=12, pad=22):
    return box(True, space, pad, "panel")


def fill(item, *children):
    for child in children:
        if child is None:
            item.layout().addStretch(1)
        elif isinstance(child, int):
            item.layout().addSpacing(child)
        elif isinstance(child, tuple):
            item.layout().addWidget(*child)
        else:
            item.layout().addWidget(child)
    return item


def row(*children, space=10):
    return fill(box(False, space), *children)


def column(*children, space=7):
    return fill(box(True, space), *children)


def rule():
    r = QFrame()
    r.setObjectName("rule")
    return r


def symbol(name, color=MUTED, size=22):
    canvas = QPixmap(size * 3, size * 3)
    canvas.fill(Qt.GlobalColor.transparent)
    p = QPainter(canvas)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size / 8, size / 8)
    p.setPen(
        QPen(
            QColor(color),
            1.45,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
    )

    def line(*points):
        for a, b in zip(points, points[1:]):
            p.drawLine(P(*a), P(*b))

    if name in ("logo", "Focus room"):
        p.drawEllipse(P(12, 12), 9, 9)
        p.drawEllipse(P(12, 12), 6, 6)
        line((12, 3), (12, 6))
        line((7, 16), (12, 12), (17, 7))
        p.setBrush(QColor(color))
        p.drawEllipse(P(12, 12), 1.4, 1.4)
    elif name == "File desk":
        line((2, 6), (9, 6), (12, 9), (22, 9), (22, 19), (2, 19), (2, 6))
        line((3, 11), (20, 11))
    elif name == "Planner":
        p.drawRoundedRect(R(4, 3, 16, 18), 2, 2)
        line((8, 9), (16, 9))
        line((8, 15), (10, 17), (16, 12))
    else:
        line((3, 3), (3, 21), (21, 21))
        for x, y in [(8, 14), (13, 6), (18, 10)]:
            line((x, 17), (x, y))
    p.end()
    canvas.setDevicePixelRatio(3)
    return QIcon(canvas)


class Week(QWidget):
    def __init__(self, rows):
        super().__init__()
        self.rows = rows
        self.setMinimumHeight(118)
        self.setAccessibleName(", ".join(f"{d} {v} minutes" for d, v in rows))

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        width = self.width() / 7
        h = self.height()
        peak = max([v for _, v in self.rows] + [1])
        p.setFont(font(11, "IBM Plex Mono"))
        for i, (day, v) in enumerate(self.rows):
            x = width * (i + 0.5)
            height = (h - 50) * v / peak
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#273e35"))
            p.drawRoundedRect(R(x - 10, 22, 20, h - 49), 5, 5)
            if v:
                p.setBrush(QColor(GOLD if i == 6 else MINT))
                p.drawRoundedRect(R(x - 10, h - 27 - height, 20, height), 4, 4)
            p.setPen(QColor(GOLD if i == 6 else MUTED))
            p.drawText(
                R(i * width, h - 22, width, 18), Qt.AlignmentFlag.AlignCenter, day
            )
            p.drawText(R(i * width, 0, width, 18), Qt.AlignmentFlag.AlignCenter, str(v))
        p.end()
