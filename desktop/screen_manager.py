from PySide6.QtCore import QObject, QPoint, QRect, QSize, Signal
from PySide6.QtGui import QGuiApplication


def clamp(point: QPoint, work: QRect, size: QSize) -> QPoint:
    right = max(work.left(), work.right() - size.width() + 1)
    bottom = max(work.top(), work.bottom() - size.height() + 1)
    return QPoint(max(work.left(), min(point.x(), right)),
                  max(work.top(), min(point.y(), bottom)))


class ScreenManager(QObject):
    changed = Signal()

    def __init__(self, app):
        super().__init__(app)
        for screen in app.screens():
            self._connect(screen)
        app.screenAdded.connect(self._added)
        app.screenRemoved.connect(lambda _: self.changed.emit())
        app.primaryScreenChanged.connect(lambda _: self.changed.emit())

    def _connect(self, screen):
        screen.availableGeometryChanged.connect(lambda _: self.changed.emit())
        screen.geometryChanged.connect(lambda _: self.changed.emit())

    def _added(self, screen):
        self._connect(screen)
        self.changed.emit()

    def work_at(self, point: QPoint) -> QRect:
        screen = QGuiApplication.screenAt(point)
        if screen is not None:
            return screen.availableGeometry()
        screens = QGuiApplication.screens()
        unit = QSize(1, 1)
        screen = min(screens, key=lambda s: (clamp(point, s.geometry(), unit) - point).manhattanLength())
        return screen.availableGeometry()

    def default_position(self, size: QSize) -> QPoint:
        work = QGuiApplication.primaryScreen().availableGeometry()
        return clamp(QPoint(work.right() - size.width() - 75, work.bottom()), work, size)
