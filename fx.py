"""جلوه‌های بصری CITYDATAPEOPLE.

این ماژول فقط ظاهر برنامه را بهتر می‌کند؛ هیچ داده‌ای را تغییر نمی‌دهد،
هیچ ویژگی بدنی‌ای را تخمین نمی‌زند و به پایگاه داده یا احراز هویت دست نمی‌زند.
"""

import random
import math

from PySide6.QtCore import (Qt, QTimer, QRect, QPoint, QPropertyAnimation,
                            QEasingCurve)
from PySide6.QtGui import QPainter, QPen, QColor, QFont
from PySide6.QtWidgets import QWidget

GREEN = QColor(85, 230, 154)
CYAN = QColor(80, 220, 255)


# ----------------------------------------------------------- HUD Overlay
class HudOverlay(QWidget):
    """حلقه‌های چرخان و براکت‌های گوشه‌ای روی تصویر هدف، هنگام تطبیق."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._angle = 0.0
        self._phase = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(28)
        self._timer.timeout.connect(self._tick)

    def start(self):
        self._angle = 0.0
        self._phase = 0.0
        self.show()
        self.raise_()
        self._timer.start()

    def stop(self):
        self._timer.stop()
        self.hide()

    def _tick(self):
        self._angle = (self._angle + 2.2) % 360
        self._phase += 0.08
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w / 2, h / 2
        radius = min(w, h) * 0.38

        # حلقه‌های چرخان با قوس‌های نامتقارن
        for i, (scale, span, alpha, speed) in enumerate(
                ((1.00, 110, 150, 1.0), (0.82, 70, 110, -1.6), (0.64, 40, 90, 2.4))):
            r = radius * scale
            pen = QPen(QColor(GREEN.red(), GREEN.green(), GREEN.blue(), alpha), 2)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            start = int((self._angle * speed + i * 120) * 16)
            p.drawArc(QRect(int(cx - r), int(cy - r), int(2 * r), int(2 * r)),
                      start, span * 16)
            p.drawArc(QRect(int(cx - r), int(cy - r), int(2 * r), int(2 * r)),
                      start + 180 * 16, span * 16)

        # نقطه‌های تیک روی حلقه بیرونی
        p.setPen(QPen(QColor(GREEN.red(), GREEN.green(), GREEN.blue(), 170), 2))
        for k in range(36):
            a = math.radians(k * 10 + self._angle * 0.3)
            r1 = radius * 1.04
            r2 = radius * (1.10 if k % 3 == 0 else 1.07)
            p.drawLine(int(cx + r1 * math.cos(a)), int(cy + r1 * math.sin(a)),
                       int(cx + r2 * math.cos(a)), int(cy + r2 * math.sin(a)))

        # براکت‌های گوشه با نبض ملایم
        pulse = 0.5 + 0.5 * math.sin(self._phase)
        p.setPen(QPen(QColor(CYAN.red(), CYAN.green(), CYAN.blue(),
                             int(120 + 110 * pulse)), 2))
        m, L = 10, 28
        for x, y, dx, dy in ((m, m, 1, 1), (w - m, m, -1, 1),
                             (m, h - m, 1, -1), (w - m, h - m, -1, -1)):
            p.drawLine(x, y, x + dx * L, y)
            p.drawLine(x, y, x, y + dy * L)

        # خط اعداد داده‌ای کوچک در پایین
        p.setFont(QFont("Consolas", 8))
        p.setPen(QColor(CYAN.red(), CYAN.green(), CYAN.blue(), 200))
        p.drawText(QRect(0, h - 34, w, 20), Qt.AlignmentFlag.AlignHCenter,
                   f"SCAN  {int(self._angle * 3.7) % 1000:03d}")
        p.end()


# ----------------------------------------------------------- Glitch Flash
class GlitchFlash(QWidget):
    """یک فلش گلیچ کوتاه با نوارهای افقی جابه‌جاشده، برای لحظه‌ی ورود نتایج."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._life = 0.0
        self._bars = []
        self._timer = QTimer(self)
        self._timer.setInterval(24)
        self._timer.timeout.connect(self._tick)

    def flash(self, duration=0.42):
        self._duration = duration
        self._life = 1.0
        self._bars = [(random.random(), random.random(), random.uniform(-26, 26),
                       random.random() < 0.5) for _ in range(14)]
        self.setGeometry(self.parentWidget().rect())
        self.show()
        self.raise_()
        self._timer.start()

    def _tick(self):
        self._life -= 0.024 / self._duration
        if self._life <= 0:
            self._timer.stop()
            self.hide()
            return
        self.update()

    def paintEvent(self, event):
        if self._life <= 0:
            return
        p = QPainter(self)
        p.setPen(Qt.PenStyle.NoPen)
        w, h = self.width(), self.height()
        for y_ratio, height_ratio, shift, cyan in self._bars:
            y = int(y_ratio * h)
            bh = max(2, int(height_ratio * 14))
            color = CYAN if cyan else GREEN
            alpha = int(90 * self._life)
            p.setBrush(QColor(color.red(), color.green(), color.blue(), alpha))
            p.drawRect(int(shift * 3), y, w, bh)
        p.end()


# ----------------------------------------------------------- Staggered Reveal
def stagger_reveal(widgets, step_ms=70, rise=22, duration_ms=380):
    """ورود پلکانی کارت‌ها: هر کارت کمی پایین‌تر شروع کرده و به جای خود می‌نشیند."""
    for i, widget in enumerate(widgets):
        if widget is None:
            continue
        QTimer.singleShot(60 + i * step_ms,
                          lambda w=widget: _rise(w, rise, duration_ms))


def _rise(widget, rise, duration_ms):
    if widget is None or not widget.isVisible():
        return
    target = widget.pos()
    anim = QPropertyAnimation(widget, b"pos", widget)
    anim.setDuration(duration_ms)
    anim.setStartValue(target + QPoint(0, rise))
    anim.setEndValue(target)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)
    anim.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)


# ----------------------------------------------------------- Stylesheet polish
EXTRA_CSS = """
QPushButton:hover { border: 1px solid #68f0a5; }
QPushButton:pressed { padding-top: 1px; }
QLineEdit:focus { border: 1px solid #55e69a; }
QComboBox:focus { border: 1px solid #55e69a; }
QScrollBar:vertical { width: 10px; background: transparent; }
QScrollBar::handle:vertical { background: #2b5039; border-radius: 5px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #55e69a; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
"""
