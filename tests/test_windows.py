import ctypes as ct
import sys
import tempfile
import unittest
from unittest.mock import patch
from ctypes import wintypes as wt
from pathlib import Path

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QWidget

from core.persistence import SaveStore
from core.pet import Pet
from desktop.companion import Companion


@unittest.skipUnless(sys.platform == "win32", "Native Windows checks")
class WindowsTests(unittest.TestCase):
    def test_tray_uses_piko_brand_and_toggles_overlay(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            self.skipTest("Windows system tray is unavailable")
        tray = self.companion.tray
        self.assertTrue(tray.isVisible())
        self.assertEqual(tray.toolTip(), "Piko — Desktop Companion")
        self.assertEqual(self.companion.visibility.text(), "Piko’yu gizle")
        tray.activated.emit(QSystemTrayIcon.ActivationReason.Trigger)
        self.assertFalse(self.overlay.isVisible())
        self.assertEqual(self.companion.visibility.text(), "Piko’yu göster")
        self.companion.visibility.trigger()
        self.assertTrue(self.overlay.isVisible())

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)
        if cls.app.platformName() != "windows":
            raise unittest.SkipTest("A native Windows Qt session is required")
        cls.user32 = ct.WinDLL("user32")
        for name, result, args in (
            ("GetForegroundWindow", wt.HWND, ()),
            ("GetWindowRect", wt.BOOL, (wt.HWND, ct.POINTER(wt.RECT))),
            ("WindowFromPoint", wt.HWND, (wt.POINT,)),
            ("GetWindowLongW", ct.c_long, (wt.HWND, ct.c_int)),
            ("SetForegroundWindow", wt.BOOL, (wt.HWND,)),
        ):
            function = getattr(cls.user32, name)
            function.restype, function.argtypes = result, args

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.pet = Pet()
        self.pet.settings.speech = 0
        self.pet.settings.hide_fullscreen = False
        self.foreground = self.user32.GetForegroundWindow()
        self.companion = Companion(self.app, SaveStore(Path(self.folder.name)), self.pet)
        self.overlay = self.companion.overlay
        QTest.qWaitForWindowExposed(self.overlay)
        QTest.qWait(120)
        self.hwnd = int(self.overlay.winId())

    def tearDown(self):
        self.companion.close()
        self.companion.deleteLater()
        self.app.processEvents()
        self.folder.cleanup()

    def test_hit_testing_focus_and_tool_window_styles(self):
        self.assertEqual(self.user32.GetForegroundWindow(), self.foreground)
        style = self.user32.GetWindowLongW(self.hwnd, -20)
        self.assertTrue(style & 0x00000080, "WS_EX_TOOLWINDOW")
        self.assertTrue(style & 0x00080000, "WS_EX_LAYERED")
        self.assertTrue(style & 0x00000008, "WS_EX_TOPMOST")
        rect = wt.RECT()
        self.assertTrue(self.user32.GetWindowRect(self.hwnd, ct.byref(rect)))
        self.assertNotEqual(self.user32.WindowFromPoint(wt.POINT(rect.left + 2, rect.top + 2)), self.hwnd)
        opaque = wt.POINT((rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2)
        self.assertEqual(self.user32.WindowFromPoint(opaque), self.hwnd)

        self.pet.settings.topmost = False
        self.overlay.configure()
        self.companion.refresh_visibility()
        QTest.qWait(80)
        style = self.user32.GetWindowLongW(int(self.overlay.winId()), -20)
        self.assertFalse(style & 0x00000008)

    def test_fullscreen_hides_and_restores_overlay(self):
        fullscreen = QWidget()
        fullscreen.setScreen(self.overlay.screen())
        self.addCleanup(fullscreen.close)
        fullscreen.showFullScreen()
        QTest.qWaitForWindowExposed(fullscreen)
        hwnd = int(fullscreen.winId())
        self.pet.settings.hide_fullscreen = True
        # Use a real fullscreen rectangle without taking focus from the desktop user.
        api = self.companion.detector.api
        with patch.object(api, "GetForegroundWindow", return_value=hwnd):
            self.companion.housekeeping()
            self.assertFalse(self.overlay.isVisible())
            self.assertFalse(self.companion.frame.isActive())
        fullscreen.close()
        QTest.qWait(100)
        self.companion.housekeeping()
        self.assertTrue(self.overlay.isVisible())
