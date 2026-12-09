import os
import sys
import tempfile
import unittest
from pathlib import Path
from time import monotonic

if sys.platform != "win32" or not os.environ.get("SESSIONNAME"):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint, QRect, QSize, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from core.persistence import SaveStore
from core.pet import Pet
from core.state_machine import State
from desktop.companion import Companion
from desktop.screen_manager import clamp


class DesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        pet = Pet()
        pet.settings.volume = 0
        pet.settings.speech = 0
        pet.settings.hide_fullscreen = False
        self.companion = Companion(self.app, SaveStore(Path(self.folder.name)), pet)
        self.overlay = self.companion.overlay
        QTest.qWaitForWindowExposed(self.overlay)
        QTest.qWait(40)

    def tearDown(self):
        self.companion.close()
        self.companion.deleteLater()
        self.app.processEvents()
        self.folder.cleanup()

    def test_transparency_and_nominal_character_size(self):
        image = self.overlay.grab().toImage()
        self.assertTrue(image.hasAlphaChannel())
        self.assertEqual(image.pixelColor(0, 0).alpha(), 0)
        self.assertGreater(image.pixelColor(image.width() // 2, image.height() // 2).alpha(), 250)
        self.assertTrue(self.overlay.windowFlags() & Qt.WindowType.WindowDoesNotAcceptFocus)

    def test_care_click_drag_drop_and_hide(self):
        self.companion.behavior.next_move = monotonic() + 120
        point = self.overlay.rect().center()
        QTest.mouseClick(self.overlay, Qt.MouseButton.LeftButton, pos=point)
        QTest.qWait(self.app.doubleClickInterval() + 100)
        self.assertEqual(self.companion.pet.needs.bond, 12)

        QTest.mousePress(self.overlay, Qt.MouseButton.LeftButton, pos=point)
        QTest.mouseMove(self.overlay, point - QPoint(0, 160))
        self.assertIs(self.companion.fsm.state, State.DRAGGED)
        QTest.mouseRelease(self.overlay, Qt.MouseButton.LeftButton, pos=point)
        self.assertIs(self.companion.fsm.state, State.FALLING)
        work = self.companion.screens.work_at(self.overlay.geometry().center())
        deadline = monotonic() + 2
        while self.companion.fsm.state is State.FALLING and monotonic() < deadline:
            QTest.qWait(20)
        self.assertEqual(self.overlay.geometry().bottom(), work.bottom())
        self.assertIs(self.companion.fsm.state, State.LANDING)
        self.assertEqual(self.overlay.animator.pose.prone, 0)
        self.companion.toggle()
        self.assertFalse(self.companion.frame.isActive())
        self.assertFalse(self.overlay.isVisible())
        self.companion.toggle()
        self.assertTrue(self.companion.frame.isActive())

    def test_high_fall_stays_fainted_then_recovers(self):
        point = self.overlay.rect().center()
        QTest.mousePress(self.overlay, Qt.MouseButton.LeftButton, pos=point)
        QTest.mouseMove(self.overlay, point - QPoint(0, 240))
        QTest.mouseRelease(self.overlay, Qt.MouseButton.LeftButton, pos=point)
        self.assertIs(self.companion.fsm.state, State.FALLING)
        deadline = monotonic() + 2
        while self.companion.fsm.state is State.FALLING and monotonic() < deadline:
            QTest.qWait(20)
        self.assertIs(self.companion.fsm.state, State.FAINTED)
        landing = self.overlay.pos()
        QTest.mousePress(self.overlay, Qt.MouseButton.LeftButton, pos=point)
        QTest.mouseMove(self.overlay, point - QPoint(0, 90))
        QTest.mouseRelease(self.overlay, Qt.MouseButton.LeftButton, pos=point)
        self.companion.care("love")
        QTest.qWait(650)
        self.assertIs(self.companion.fsm.state, State.FAINTED)
        self.assertGreater(self.overlay.animator.pose.prone, .95)
        self.assertEqual(self.overlay.pos(), landing)
        self.assertEqual(self.companion.pet.needs.bond, 10)
        deadline = monotonic() + 4
        while self.companion.fsm.state is State.FAINTED and monotonic() < deadline:
            QTest.qWait(40)
        self.assertIs(self.companion.fsm.state, State.IDLE)
        QTest.qWait(450)
        self.assertLess(self.overlay.animator.pose.prone, .05)

    def test_three_consecutive_drops_cry_until_clicked(self):
        point = self.overlay.rect().center()
        for expected in (State.LANDING, State.LANDING, State.CRYING):
            QTest.mousePress(self.overlay, Qt.MouseButton.LeftButton, pos=point)
            QTest.mouseMove(self.overlay, point - QPoint(0, 65))
            QTest.mouseRelease(self.overlay, Qt.MouseButton.LeftButton, pos=point)
            self.assertIs(self.companion.fsm.state, State.FALLING)
            deadline = monotonic() + 2
            while self.companion.fsm.state is State.FALLING and monotonic() < deadline:
                QTest.qWait(20)
            self.assertIs(self.companion.fsm.state, expected)
        landing = self.overlay.pos()
        QTest.qWait(500)
        self.assertEqual(self.overlay.pos(), landing)
        self.assertIs(self.companion.fsm.state, State.CRYING)
        QTest.mouseClick(self.overlay, Qt.MouseButton.LeftButton, pos=point)
        QTest.qWait(self.app.doubleClickInterval() + 220)
        self.assertIs(self.companion.fsm.state, State.WALKING)
        self.assertNotEqual(self.overlay.pos(), landing)
        self.assertEqual(self.companion.pet.needs.bond, 12)

    def test_roaming_moves_within_work_area(self):
        work = self.companion.screens.work_at(self.overlay.geometry().center())
        self.overlay.move(work.left(), self.overlay.y())
        self.companion.fx = self.overlay.x()
        self.companion.behavior.direction = -1
        self.companion.fsm.enter(State.WALKING, monotonic(), 1)
        QTest.qWait(420)
        self.assertGreater(self.overlay.x(), work.left())
        self.assertTrue(work.contains(self.overlay.geometry()))

    def test_double_click_and_care_menu(self):
        dialogs = []

        def close_panel():
            panel = self.app.activeModalWidget()
            if panel is not None:
                dialogs.append(panel.windowTitle())
                panel.reject()

        QTimer.singleShot(100, close_panel)
        QTest.mouseDClick(self.overlay, Qt.MouseButton.LeftButton, pos=self.overlay.rect().center())
        self.assertEqual(dialogs, ["Piko"])
        self.assertEqual(self.companion.pet.needs.bond, 10)

        QTest.mouseClick(self.overlay, Qt.MouseButton.RightButton, pos=self.overlay.rect().center())
        self.assertTrue(self.companion.menu.isVisible())
        self.companion.menu.actions()[0].trigger()
        self.companion.menu.hide()
        self.assertIs(self.companion.fsm.state, State.EATING)
        self.assertEqual(self.companion.pet.needs.satiety, 100)

    def test_negative_monitor_coordinates_clamp(self):
        work = QRect(-1600, -120, 1600, 900)
        self.assertEqual(clamp(QPoint(700, 1100), work, QSize(134, 161)), QPoint(-134, 619))
