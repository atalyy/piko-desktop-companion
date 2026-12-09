from math import sin

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient

from core.state_machine import State
from rendering.animator import Pose

WIDTH = 134
HEIGHT = 127
FOOT = 113


def ellipse(p: QPainter, color, x: float, y: float, w: float, h: float) -> None:
    p.setBrush(color)
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(QRectF(x, y, w, h))


def stroke(p: QPainter, path: QPainterPath, color: str, width: float) -> None:
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(color), width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawPath(path)


def gradient(cx, cy, radius, top, middle, bottom):
    paint = QRadialGradient(QPointF(cx, cy), radius)
    for stop, color in ((0, top), (.68, middle), (1, bottom)):
        paint.setColorAt(stop, QColor(color))
    return paint


class Character:
    def __init__(self):
        self.layers: dict[str, QPixmap] = {}
        self.density = 0.0

    def _prepare(self, density: float) -> None:
        if self.density == density:
            return
        self.density = density
        self.layers.clear()
        for name, width, height, draw in (
            ("body", 97, 102, self._body),
            ("arm", 23, 33, self._arm),
            ("foot", 30, 20, self._foot),
        ):
            layer = QPixmap(round(width * density), round(height * density))
            layer.fill(Qt.GlobalColor.transparent)
            painter = QPainter(layer)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.scale(layer.width() / width, layer.height() / height)
            draw(painter)
            painter.end()
            self.layers[name] = layer

    def _body(self, p):
        outline = QPainterPath(QPointF(49, 2))
        outline.cubicTo(78, 2, 94, 21, 94, 51)
        outline.cubicTo(94, 81, 75, 99, 49, 99)
        outline.cubicTo(24, 99, 3, 85, 3, 52)
        outline.cubicTo(3, 24, 20, 2, 49, 2)
        p.setPen(QPen(QColor("#e18b12"), 1.3))
        p.setBrush(gradient(34, 25, 86, "#fff5a3", "#ffd145", "#f3a11b"))
        p.drawPath(outline)
        shine = QPainterPath(QPointF(17, 34))
        shine.cubicTo(21, 23, 29, 17, 42, 15)
        stroke(p, shine, "#fff3a1", 3.2)

    def _arm(self, p):
        ellipse(p, gradient(9, 10, 22, "#ffe680", "#ffc642", "#e89115"), 2, 2, 19, 28)

    def _foot(self, p):
        ellipse(p, gradient(13, 6, 20, "#ffe16c", "#ffbf33", "#dd8011"), 1, 2, 28, 16)
        toe = QPainterPath(QPointF(20, 11))
        toe.quadTo(21, 13, 21, 15)
        stroke(p, toe, "#e89b24", 1)

    def _limb(self, p, name, x, y, w, h, angle):
        p.save()
        p.translate(x, y)
        p.rotate(angle)
        image = self.layers[name]
        p.drawPixmap(QRectF(-w / 2, 0, w, h), image, QRectF(image.rect()))
        p.restore()

    def draw(self, p: QPainter, pose: Pose, state: State, blink: float, t: float,
             *, scale: float, dpr: float, outfit: str = "plain") -> None:
        self._prepare(round(scale * dpr, 3))
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.save()
        p.scale(scale, scale)
        shadow = QRadialGradient(QPointF(67, 114), 42)
        shadow.setColorAt(0, QColor(75, 40, 20, max(0, 75 - int(pose.lift * 2))))
        shadow.setColorAt(1, QColor(75, 40, 20, 0))
        p.save()
        p.translate(0, 114)
        p.scale(1, .16)
        p.translate(0, -114)
        ellipse(p, shadow, 25, 72, 84, 84)
        p.restore()

        p.translate(0, -pose.lift)
        for side in (-1, 1):
            step = side * pose.stride
            foot_y = 95 - max(0, step) * .52
            self._limb(p, "foot", 67 + side * 23 + step * .5, foot_y, 30, 20, step)
        p.translate(67, 103)
        p.rotate(pose.lean)
        p.scale(1 - .47 * pose.stretch, 1 + pose.stretch)
        p.translate(-67, -103)
        image = self.layers["body"]
        p.drawPixmap(QRectF(18.5, 9, 97, 102), image, QRectF(image.rect()))
        for side in (-1, 1):
            self._limb(p, "arm", 67 + side * 42, 67 - abs(pose.arm) * .55,
                       23, 33, -side * (22 + pose.arm * 5))
        if outfit == "leaf":
            self._leaf(p)
        self._face(p, pose, state, blink, t)
        p.restore()

    def _leaf(self, p):
        leaf = QPainterPath(QPointF(67, 14))
        leaf.cubicTo(62, 3, 74, 1, 85, 3)
        leaf.cubicTo(82, 11, 75, 16, 67, 14)
        p.setPen(QPen(QColor("#368958"), 1.5))
        p.setBrush(QColor("#73c97a"))
        p.drawPath(leaf)

    def _face(self, p, pose, state, blink, t):
        sleepy = state in {State.SLEEPING, State.YAWNING}
        startled = state in {State.CURIOUS, State.DRAGGED, State.FALLING}
        sad = state is State.SAD
        for side in (-1, 1):
            x = 67 + side * 18
            ellipse(p, QColor(239, 112, 58, 95), x + side * 7 - 7, 68, 14, 7)
            if sleepy or blink > .78:
                eye = QPainterPath(QPointF(x - 9, 53))
                eye.quadTo(x, 62 if sleepy else 57, x + 9, 53)
                stroke(p, eye, "#653921", 2.8)
            else:
                height = (30 if startled else 26) * (1 - blink * .83)
                ellipse(p, QColor("#a05a25"), x - 12, 53 - height / 2, 24, height + 1)
                ellipse(p, QColor("#fffbed"), x - 10.7, 54 - height / 2, 21.4, height - 1)
                px, py = x + pose.gaze_x, 53 + pose.gaze_y * (1 - blink)
                pupil_height = min(19 if startled else 17, height - 3)
                ellipse(p, QColor("#351e2b"), px - 7, py - pupil_height / 2, 14, pupil_height)
                if blink < .45:
                    ellipse(p, QColor("#ffffff"), px - 4.6, py - pupil_height / 2 + 2, 5, 5)
                    ellipse(p, QColor("#f0ac78"), px + 2.6, py + 3, 2.5, 2.5)
            if sad or startled:
                brow = QPainterPath(QPointF(x - 7, 34))
                brow.quadTo(x, 30 if startled else 34 + side * 3, x + 7, 34 + (side * 4 if sad else 0))
                stroke(p, brow, "#a35a21", 2.3)

        if state is State.SLEEPING or sad:
            mouth = QPainterPath(QPointF(57, 81))
            mouth.quadTo(67, 73 if sad else 87, 77, 81)
            stroke(p, mouth, "#713726", 2.6)
            return

        width = 13 if startled else 18
        depth = 23 + (3 if state is State.HAPPY else 0)
        if state is State.EATING:
            depth = 9 + 15 * abs(sin(t * 8))
        if state is State.YAWNING:
            width = 11
            depth = 10 + 21 * sin(min(1, t / 1.35) * 3.14159)
        mouth = QPainterPath(QPointF(67 - width, 71))
        mouth.quadTo(67, 76, 67 + width, 71)
        mouth.cubicTo(68 + width, 71 + depth * .62, 76, 71 + depth, 67, 71 + depth)
        mouth.cubicTo(58, 71 + depth, 66 - width, 71 + depth * .62, 67 - width, 71)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#642938"))
        p.drawPath(mouth)
        p.save()
        p.setClipPath(mouth)
        tongue_y = 71 + depth * .58
        ellipse(p, QColor("#f77c9d"), 55, tongue_y, 24, depth * .55)
        ellipse(p, QColor("#ffabc0"), 57, tongue_y + 2, 9, 4)
        p.restore()
