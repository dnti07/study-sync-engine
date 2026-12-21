"""Resolution-independent mechanical dial, rendered directly by Qt."""

from math import cos, pi, sin

from PySide6.QtCore import QPointF as P
from PySide6.QtCore import QRectF as R
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget

from .journal import display_time
from .theme import GOLD, INK, MINT, MUTED, font


class Dial(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(304)
        self.setMinimumWidth(300)
        self.left = 1500
        self.total = self.left
        self.phase = "Ready"

    def set_time(self, left, total, phase):
        self.left = left
        self.total = total
        self.phase = phase
        label = phase + ", " + display_time(left)
        if label != self.accessibleName():
            self.setAccessibleName(label)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(self.width() / 2, self.height() / 2)
        scale = min(self.width(), self.height()) / 390
        p.scale(scale, scale)
        p.setPen(Qt.PenStyle.NoPen)
        for x in (-1, 1):
            for j in range(8):
                p.setPen(QPen(QColor(181, 161, 110, 38), 0.65))
                p.drawEllipse(P(253 * x, 8), 98 + j * 9, 170 + j * 8)
        shadow = QRadialGradient(0, 12, 195)
        shadow.setColorAt(0, QColor(0, 0, 0, 180))
        shadow.setColorAt(1, QColor(0, 0, 0, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(shadow)
        p.drawEllipse(P(0, 10), 195, 195)
        bronze = QLinearGradient(-161, -125, 123, 164)
        for pos, color in [
            (0, "#976936"),
            (0.23, "#e4c692"),
            (0.45, "#8e653b"),
            (0.65, "#5b4328"),
            (0.85, "#d6ad6f"),
            (1, "#634425"),
        ]:
            bronze.setColorAt(pos, QColor(color))
        p.setBrush(bronze)
        p.drawEllipse(P(), 179, 179)
        face = QRadialGradient(-35, -60, 231)
        face.setColorAt(0, QColor("#294a3d"))
        face.setColorAt(0.7, QColor("#132d25"))
        face.setColorAt(1, QColor("#091b18"))
        p.setBrush(face)
        p.drawEllipse(P(), 173, 173)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for radius, color in [
            (175, "#47331e"),
            (168, "#64735a"),
            (144, "#89714c"),
            (131, "#3c5644"),
            (128, "#485b47"),
        ]:
            p.setPen(QPen(QColor(color), 0.8))
            p.drawEllipse(P(), radius, radius)
        for i in range(120):
            angle = i * pi / 60
            size = 14 if i % 10 == 0 else 9 if i % 2 == 0 else 4
            p.setPen(
                QPen(
                    QColor(GOLD if i % 2 == 0 else "#726647"),
                    2 if i % 10 == 0 else 0.95,
                )
            )
            p.drawLine(
                P(163 * cos(angle), 163 * sin(angle)),
                P((163 - size) * cos(angle), (163 - size) * sin(angle)),
            )
        ratio = max(0, min(1, self.left / max(1, self.total)))
        p.setPen(
            QPen(
                QColor(MINT if self.phase == "Break" else GOLD),
                3.2,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
            )
        )
        p.drawArc(R(-138, -138, 276, 276), 90 * 16, int(-5760 * ratio))
        angle = 2 * pi * ratio - pi / 2
        p.setBrush(QColor("#ffdfa5"))
        p.setPen(QPen(QColor("#d19a50"), 2))
        p.drawEllipse(P(138 * cos(angle), 138 * sin(angle)), 4.1, 4.1)

        def letters(y, content, size, kind, color):
            p.setPen(QColor(color))
            p.setFont(font(size, kind))
            p.drawText(R(-129, y - 50, 258, 100), Qt.AlignmentFlag.AlignCenter, content)

        letters(-72, "  ".join(self.phase.upper()), 12, "IBM Plex Mono", GOLD)
        stamp = display_time(self.left)
        letters(-7, stamp, 81 if len(stamp) == 5 else 68, "Instrument Serif", INK)
        letters(63, "M I N    /    S E C", 11, "IBM Plex Mono", MUTED)
        p.setPen(QPen(QColor(GOLD), 0.8))
        p.drawLine(P(-33, 92), P(33, 92))
        p.setBrush(QColor(GOLD))
        p.drawEllipse(P(0, 92), 3, 3)
        p.end()
