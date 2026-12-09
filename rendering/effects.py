from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter
from PySide6.QtWidgets import QWidget

from desktop.overlay import FLAGS, HEADROOM
from desktop.screen_manager import clamp


class Bubble(QWidget):
    def __init__(self):
        super().__init__(None, FLAGS | Qt.WindowType.WindowTransparentForInput)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.font_for_bubble = QFont("Segoe UI", 10)
        self.text = ""

    def speak(self, text, overlay, work):
        self.text = text
        metrics = QFontMetrics(self.font_for_bubble)
        self.resize(metrics.horizontalAdvance(text) + 24, metrics.height() + 16)
        self.follow(overlay, work)
        self.show()
        self.update()

    def follow(self, overlay, work):
        x = overlay.x() + (overlay.width() - self.width()) // 2
        y = overlay.y() + round(HEADROOM * overlay.scale) - self.height()
        if y < work.top():
            y = overlay.geometry().bottom() + 2
        self.move(clamp(QPoint(x, y), work, self.size()))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor("#fff6df"))
        painter.setPen(QColor("#e7c990"))
        painter.drawRoundedRect(self.rect().adjusted(1, 1, -2, -2), 10, 10)
        painter.setFont(self.font_for_bubble)
        painter.setPen(QColor("#4d3425"))
        painter.drawText(QRect(self.rect()), Qt.AlignmentFlag.AlignCenter, self.text)
        painter.end()
