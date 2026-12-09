from math import ceil
from time import monotonic

from PySide6.QtCore import QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QApplication, QWidget

from core.state_machine import State
from rendering.character import Character, HEIGHT, WIDTH

HEADROOM = 34
FLAGS = (Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint |
         Qt.WindowType.WindowDoesNotAcceptFocus | Qt.WindowType.NoDropShadowWindowHint)


class Overlay(QWidget):
    loved = Signal()
    status_requested = Signal()
    menu_requested = Signal(QPoint)
    drag_started = Signal()
    drag_moved = Signal(QPoint, QPoint)
    drag_finished = Signal()

    def __init__(self, pet, fsm, animator):
        super().__init__(None, FLAGS)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.pet = pet
        self.fsm = fsm
        self.animator = animator
        self.character = Character()
        self.gaze = (0.0, 0.0)
        self.facing = 1
        self.fall_pitch = 0.0
        self.last_frame = monotonic()
        self.press = None
        self.dragging = False
        self.double_click = False
        self.click = QTimer(self, singleShot=True)
        self.click.timeout.connect(self.loved)
        self.configure()

    @property
    def scale(self):
        return self.pet.settings.size / 100

    def configure(self):
        top = self.pet.settings.topmost
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, top)
        self.setFixedSize(ceil(WIDTH * self.scale), ceil((HEIGHT + HEADROOM) * self.scale))

    def paintEvent(self, event):
        now = monotonic()
        pose, blink = self.animator.sample(self.fsm, now, min(.25, now - self.last_frame),
                                           self.facing, self.gaze, fall_pitch=self.fall_pitch)
        self.last_frame = now
        painter = QPainter(self)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        painter.fillRect(event.rect(), Qt.GlobalColor.transparent)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        painter.translate(0, HEADROOM * self.scale)
        self.character.draw(painter, pose, self.fsm.state, blink, now - self.fsm.started,
                            scale=self.scale, dpr=self.devicePixelRatioF(), outfit=self.pet.outfit)
        painter.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.fsm.state is not State.FAINTED:
            self.press = event.globalPosition().toPoint()
            self.offset = self.press - self.pos()
            self.double_click = False

    def mouseMoveEvent(self, event):
        if self.press is None or not event.buttons() & Qt.MouseButton.LeftButton:
            return
        point = event.globalPosition().toPoint()
        if not self.dragging and (point - self.press).manhattanLength() >= QApplication.startDragDistance():
            if self.fsm.state is State.CRYING:
                self.press = None
                return
            self.click.stop()
            self.dragging = True
            self.drag_started.emit()
        if self.dragging:
            self.drag_moved.emit(point - self.offset, point)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.dragging:
                self.dragging = False
                self.drag_finished.emit()
            elif self.press is not None and not self.double_click:
                self.click.start(QApplication.doubleClickInterval())
            self.press = None
        elif event.button() == Qt.MouseButton.RightButton:
            self.menu_requested.emit(event.globalPosition().toPoint())

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.click.stop()
            self.double_click = True
            self.press = None
            self.status_requested.emit()

    def hideEvent(self, event):
        self.click.stop()
        self.press = None
        if self.dragging:
            self.dragging = False
            self.drag_finished.emit()
        super().hideEvent(event)
