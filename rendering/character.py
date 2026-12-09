from math import cos, pi, sin

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient

from core.state_machine import State
from rendering.animator import Pose

WIDTH = 134
HEIGHT = 127
FOOT = 113

INK = "#642811"
MOUTH_INK = "#823429"
WHITE = "#fffbdc"


def ellipse(p, color, x, y, width, height):
    p.setBrush(color)
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(QRectF(x, y, width, height))


def fill(p, path, brush, outline=None, width=1.5):
    p.setBrush(brush)
    p.setPen(QPen(QColor(outline), width, Qt.PenStyle.SolidLine,
                  Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
             if outline else Qt.PenStyle.NoPen)
    p.drawPath(path)


def stroke(p, path, color, width):
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(color), width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawPath(path)


def stops(gradient, colors):
    for at, color in colors:
        gradient.setColorAt(at, QColor(color))
    return gradient


class Character:
    def __init__(self):
        self.layers: dict[str, QPixmap] = {}
        self.density = 0.0

    def _prepare(self, density):
        if self.density == density:
            return
        self.density = density
        self.layers.clear()
        for name, width, height, draw in (
            ("body", 104, 100, self._body),
            ("arm", 23, 24, self._arm),
            ("foot", 25, 20, self._foot),
            ("shadow", 94, 13, self._shadow),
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
        # Main illustration: a broad lower cheek and a taller, fuller left crown.
        outline = QPainterPath(QPointF(53, 3))
        outline.cubicTo(80, 2, 101, 21, 101, 48)
        outline.cubicTo(102, 74, 83, 94, 53, 95)
        outline.cubicTo(22, 96, 4, 79, 5, 52)
        outline.cubicTo(6, 24, 23, 4, 53, 3)
        outline.closeSubpath()
        yellow = stops(QRadialGradient(QPointF(45, 27), 84), (
            (0, "#fff0a0"), (.62, "#ffe88a"), (.84, "#ffdb69"), (1, "#f9bf43"),
        ))
        fill(p, outline, yellow)
        p.save()
        p.setClipPath(outline)
        rim = QPainterPath(QPointF(3, 59))
        rim.cubicTo(17, 77, 34, 83, 52, 84)
        rim.cubicTo(76, 84, 94, 70, 104, 54)
        rim.lineTo(104, 100)
        rim.lineTo(0, 100)
        rim.closeSubpath()
        warm = stops(QLinearGradient(0, 60, 0, 96), (
            (0, "#00ffca57"), (1, "#f9bd47"),
        ))
        fill(p, rim, warm)
        p.translate(35, 13)
        p.rotate(-22)
        ellipse(p, QColor(255, 252, 224, 229), -9, -2.8, 18, 5.6)
        ellipse(p, QColor(255, 252, 224, 209), -14.4, -1.3, 3.5, 2.5)
        p.restore()
        stroke(p, outline, INK, 1.55)

    def _arm(self, p):
        # The inner end blends into the cheek while the outside has the drawn contour.
        shape = QPainterPath(QPointF(20.8, 11))
        shape.cubicTo(18, 4, 12, 1, 7.1, 2)
        shape.cubicTo(1, 3.3, -.4, 10.3, 3.2, 16.1)
        shape.cubicTo(6.2, 21.1, 12.2, 22.2, 17.1, 21.4)
        shape.cubicTo(21.5, 20.3, 22.2, 16.2, 20.8, 11)
        color = stops(QRadialGradient(QPointF(12, 9), 16), (
            (0, "#fff0a3"), (.57, "#ffe487"), (1, "#f6b63b"),
        ))
        fill(p, shape, color)
        ink = QPainterPath(QPointF(20.6, 10.8))
        ink.cubicTo(17.6, 4, 12, 1, 7.1, 2)
        ink.cubicTo(1, 3.3, -.4, 10.3, 3.2, 16.1)
        ink.cubicTo(6.2, 21.1, 12.6, 22.2, 17.5, 21.3)
        stroke(p, ink, INK, 1.5)

    def _foot(self, p):
        shape = QPainterPath(QPointF(7, 2))
        shape.cubicTo(11, .1, 21, 1, 23, 4.8)
        shape.cubicTo(23.5, 8.6, 20, 15.5, 16.4, 17.3)
        shape.cubicTo(12.6, 19.7, 2.7, 19.5, 1.8, 14.7)
        shape.cubicTo(.8, 11.2, 3.5, 4, 7, 2)
        shape.closeSubpath()
        yellow = stops(QRadialGradient(QPointF(10, 13), 14), (
            (0, "#fff0a1"), (.52, "#ffdb6c"), (1, "#e99c29"),
        ))
        fill(p, shape, yellow, INK)

    def _shadow(self, p):
        p.translate(47, 6.5)
        p.scale(1, .137)
        tint = stops(QRadialGradient(QPointF(0, 0), 47), (
            (0, "#75963532"), (.52, "#40b75d51"), (1, "#00d57765"),
        ))
        ellipse(p, tint, -47, -47, 94, 94)

    def _layer(self, p, name, x, y, width, height):
        image = self.layers[name]
        p.drawPixmap(QRectF(x, y, width, height), image, QRectF(image.rect()))

    def _limb(self, p, name, x, y, width, height, angle, mirror):
        p.save()
        p.translate(x, y)
        p.rotate(angle)
        if mirror:
            p.scale(-1, 1)
        self._layer(p, name, -width / 2, 0, width, height)
        p.restore()

    def draw(self, p: QPainter, pose: Pose, state: State, blink: float, t: float,
             *, scale: float, dpr: float, outfit: str = "plain") -> None:
        self._prepare(round(scale * dpr, 3))
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.save()
        p.scale(scale, scale)
        p.setOpacity(max(0.2, 1 - pose.lift * .027))
        self._layer(p, "shadow", 20, 107, 94, 13)
        p.setOpacity(1)
        if state is State.FAINTED:
            self._dizzy_stars(p, t, pose.prone)
        p.translate(0, -pose.lift)
        p.translate(67, FOOT)
        p.scale(1 + .05 * pose.prone, 1 - .49 * pose.prone)
        p.translate(-67, -FOOT)

        resting = state in {State.SITTING, State.SLEEPING}
        if not resting:
            for side in (-1, 1):
                step = side * pose.stride
                x = 66 + side * (19 + 12 * pose.prone) + step * .52
                y = 94 - max(0, step) * .52 - 86 * pose.prone
                self._limb(p, "foot", x, y, 23, 20, step + side * (3 + 17 * pose.prone), side > 0)
        p.translate(67, 103)
        p.rotate(pose.lean * (1 - pose.prone))
        p.scale(1 - .47 * pose.stretch, 1 + pose.stretch)
        p.translate(-67, -103)
        self._layer(p, "body", 15, 7, 104, 100)

        for side in (-1, 1):
            # Alternating arm swings let each cheek-side paw move on its own pivot.
            arm_lift = pose.arm + side * pose.stride * .75
            x = 66 + side * (43 - 4 * pose.prone)
            y = 58.3 + side * 1.5 - arm_lift * .56 + 17 * pose.prone
            self._limb(p, "arm", x, y, 21, 24, -side * (5 + arm_lift * 4 + 22 * pose.prone), side > 0)
        if outfit == "leaf":
            self._leaf(p)
        # The face foreshortens toward the floor as the crown and back come into view.
        opacity = min(1, max(0, 1.65 - 2.2 * pose.prone))
        if opacity:
            p.setOpacity(opacity)
            p.translate(0, 64 + 30 * pose.prone)
            p.scale(1, 1 - .9 * pose.prone)
            p.translate(0, -64)
            self._face(p, pose, state, blink, t)
        p.restore()
        if resting:
            p.save()
            p.scale(scale, scale)
            for side in (-1, 1):
                self._limb(p, "foot", 66 + side * 24, 95, 22, 19, side * 14, side > 0)
            p.restore()

    def _leaf(self, p):
        leaf = QPainterPath(QPointF(67, 14))
        leaf.cubicTo(62, 3, 74, 1, 85, 3)
        leaf.cubicTo(82, 11, 75, 16, 67, 14)
        fill(p, leaf, QColor("#73c97a"), "#368958")

    def _dizzy_stars(self, p, t, prone):
        for phase in (t * 3.2, t * 3.2 + pi):
            x, y = 67 + 27 * cos(phase), 13 + 39 * prone + 5 * sin(phase)
            radius = 5 + sin(phase)
            star = QPainterPath(QPointF(x, y - radius))
            star.quadTo(x + 1.4, y - 1.4, x + radius, y)
            star.quadTo(x + 1.4, y + 1.4, x, y + radius)
            star.quadTo(x - 1.4, y + 1.4, x - radius, y)
            star.quadTo(x - 1.4, y - 1.4, x, y - radius)
            fill(p, star, QColor("#ffe17b"), "#cc771c", 1.1)

    def _face(self, p, pose, state, blink, t):
        if state is State.FAINTED:
            self._fainted_face(p)
            return
        if state is State.CRYING:
            self._crying_face(p, t)
            return

        sleeping = state is State.SLEEPING
        yawning = state is State.YAWNING
        sad = state is State.SAD
        startled = state in {State.CURIOUS, State.DRAGGED, State.FALLING}
        for side in (-1, 1):
            x = 67 + side * 25
            y = 34.5 - side * 3
            if state is State.PLAYING and side > 0:
                wink = QPainterPath(QPointF(x + 12, y - 6))
                wink.quadTo(x + 3, y - 1, x - 6, y + 5)
                wink.quadTo(x + 4, y + 2, x + 12, y + 4)
                stroke(p, wink, INK, 2.1)
            elif startled and blink < .8:
                self._open_eye(p, x + side * -5, y + 3.5, pose, blink)
            elif state is State.PLAYING and side > 0:
                wink = QPainterPath(QPointF(x + 7, y - 7))
                wink.quadTo(x, y - 3, x - 6, y + 2)
                wink.quadTo(x + 3, y - .5, x + 10, y + 1)
                stroke(p, wink, INK, 2.35)
            elif sleeping or yawning or sad or blink >= .72:
                relaxed = sleeping or yawning or sad
                eye = QPainterPath(QPointF(x - 12, y))
                eye.cubicTo(x - 4, y + (7 if relaxed else 2),
                            x + 5, y + (7 if relaxed else 2), x + 12, y + (0 if relaxed else -1))
                stroke(p, eye, INK, 1.9)
            else:
                # The wide, tapered smile lines are the eyes in Piko's main pose.
                arch = 7.6 - blink * 6
                y += pose.gaze_y * .22
                x += pose.gaze_x * .27
                eye = QPainterPath(QPointF(x - 14, y + (5 if side < 0 else 2)))
                eye.cubicTo(x - 7, y - arch, x + 8, y - arch, x + 14, y - (2 if side < 0 else -3))
                eye.cubicTo(x + 5, y - arch + 2.5, x - 5, y - arch + 4.4,
                            x - 14, y + (5 if side < 0 else 2))
                fill(p, eye, QColor(INK))

        if sad:
            mouth = QPainterPath(QPointF(57, 72))
            mouth.quadTo(66, 62, 76, 72)
            stroke(p, mouth, MOUTH_INK, 2.1)
        elif startled or sleeping or yawning or state is State.EATING:
            self._round_mouth(p, pose, state, t)
        else:
            self._grin(p, pose, state, t)

    def _crying_face(self, p, t):
        for side in (-1, 1):
            x = 67 + side * 22
            eye = QPainterPath(QPointF(x - 10, 45 - side * 2))
            eye.quadTo(x, 39, x + 10, 45 + side * 2)
            stroke(p, eye, INK, 2.4)
            phase = (t * 1.8 + (0 if side < 0 else .45)) % 1
            tx, ty = x + side * (7 + 6 * phase), 48 + 31 * phase
            tear = QPainterPath(QPointF(tx, ty))
            tear.cubicTo(tx + 2, ty + 4, tx + 5, ty + 6, tx + 5, ty + 9)
            tear.cubicTo(tx + 5, ty + 15, tx - 5, ty + 15, tx - 5, ty + 9)
            tear.cubicTo(tx - 5, ty + 6, tx - 2, ty + 4, tx, ty)
            p.save()
            p.setOpacity(p.opacity() * min(1, phase * 8, (1 - phase) * 5))
            fill(p, tear, QColor("#93e5fc"), "#478cbe", 1.2)
            ellipse(p, QColor("#e9fbff"), tx - 2.6, ty + 7, 2, 3.2)
            p.restore()
        height = 12 + 7 * abs(sin(t * 8))
        mouth = QPainterPath()
        mouth.addEllipse(QRectF(56, 61, 22, height))
        self._paint_mouth(p, mouth, 61, 61 + height)

    def _fainted_face(self, p):
        for x, y in ((46, 44), (86, 42)):
            eye = QPainterPath(QPointF(x - 4.5, y - 4.5))
            eye.lineTo(x + 4.5, y + 4.5)
            eye.moveTo(x - 4.5, y + 4.5)
            eye.lineTo(x + 4.5, y - 4.5)
            stroke(p, eye, INK, 2.3)
        mouth = QPainterPath()
        mouth.addEllipse(QRectF(59, 64, 16, 8))
        self._paint_mouth(p, mouth, 64, 72)

    def _open_eye(self, p, x, y, pose, blink):
        height = 17 * (1 - blink * .76)
        ellipse(p, QColor(INK), x - 4.65, y - height / 2, 9.3, height)
        ellipse(p, QColor(WHITE), x - 2.4 + pose.gaze_x * .33,
                y - height * .31 + pose.gaze_y * .24, 4.8, height * .62)

    def _grin(self, p, pose, state, t):
        # High right corner and a large tongue over the lower lip of the hero pose.
        happy = state is State.HAPPY
        drop = (1.6 + 1.1 * sin(9 * t)) if happy else .55 * sin(3 * t)
        mouth = QPainterPath(QPointF(40, 49))
        mouth.cubicTo(55, 41, 85, 37, 98, 41)
        mouth.cubicTo(98, 55, 91, 72 + drop, 77, 74 + drop)
        mouth.cubicTo(59, 77 + drop, 45, 71, 40, 49)
        mouth.closeSubpath()
        self._paint_mouth(p, mouth, 42, 77)
        self._tongue(p, 73 + pose.gaze_x * .17, 62 + drop, 33, 28 + (1.5 if happy else 0))

    def _round_mouth(self, p, pose, state, t):
        center = 68 + pose.gaze_x * .55
        if state is State.EATING:
            chew = abs(sin(t * 9))
            width, height = 15 + 5 * (1 - chew), 3.8 + 11 * chew
        elif state is State.YAWNING:
            openness = sin(pi * min(1, t / 1.35))
            width, height = 9 + 5 * openness, 6 + 13 * openness
        elif state is State.SLEEPING:
            width, height = 14, 6 + sin(t * 2)
        else:
            width, height = 12, 19
        y = 62 if state in {State.CURIOUS, State.DRAGGED, State.FALLING} else 65
        mouth = QPainterPath()
        mouth.addEllipse(QRectF(center - width / 2, y, width, height))
        self._paint_mouth(p, mouth, y, y + height)
        p.save()
        p.setClipPath(mouth)
        self._tongue(p, center, y + height * .42, width * .78, height * .79)
        p.restore()

    def _paint_mouth(self, p, path, top, bottom):
        cavity = stops(QLinearGradient(0, top, 0, bottom), (
            (0, "#a63845"), (.52, "#e8777b"), (1, "#f99594"),
        ))
        fill(p, path, cavity, MOUTH_INK, 1.55)

    def _tongue(self, p, x, y, width, height):
        p.save()
        p.translate(x, y)
        p.scale(width / 33, height / 28)
        tongue = QPainterPath(QPointF(-16, 7))
        tongue.cubicTo(-14, 0, -6, -2, -1, .2)
        tongue.cubicTo(6, -5, 14, -1.5, 16, 4)
        tongue.cubicTo(20, 14, 13, 26, 5, 27)
        tongue.cubicTo(-4, 30, -13, 25, -14.5, 15)
        tongue.cubicTo(-15, 11, -15, 9, -16, 7)
        tongue.closeSubpath()
        shade = stops(QLinearGradient(0, 0, 0, 29), (
            (0, "#ffaaa7"), (.35, "#ff9496"), (.78, "#ff9294"), (1, "#ed6673"),
        ))
        fill(p, tongue, shade, MOUTH_INK, 1.35)
        crease = QPainterPath(QPointF(-1, .7))
        crease.cubicTo(3, 4.2, 3.9, 10.2, 4.1, 15.5)
        stroke(p, crease, "#e46974", 1.05)
        glint = QPainterPath(QPointF(-13.9, 6.2))
        glint.quadTo(-9, -.35, -2.7, 1.8)
        stroke(p, glint, "#ffbfba", .95)
        p.restore()
