from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from core.state_machine import State
from locales import tr
from rendering.animator import Pose
from rendering.character import Character


def create_tray(parent, toggle, status, wardrobe, settings, quit_app):
    icon = QPixmap(64, 64)
    icon.fill(Qt.GlobalColor.transparent)
    painter = QPainter(icon)
    painter.translate(-7, -4)
    Character().draw(painter, Pose(), State.IDLE, 0, 0, scale=.58, dpr=1)
    painter.end()
    tray = QSystemTrayIcon(QIcon(icon), parent)
    tray.setToolTip(tr("app"))
    menu = QMenu(parent)
    visibility = menu.addAction(tr("hide"), toggle)
    menu.addAction(tr("status"), status)
    menu.addAction(tr("wardrobe"), wardrobe)
    menu.addAction(tr("settings"), settings)
    menu.addSeparator()
    menu.addAction(tr("quit"), quit_app)
    tray.setContextMenu(menu)
    tray.activated.connect(lambda reason: toggle() if reason == QSystemTrayIcon.ActivationReason.Trigger else None)
    tray.show()
    return tray, visibility
