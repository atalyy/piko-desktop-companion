import ctypes as ct
import sys
from ctypes import wintypes as wt


class MonitorInfo(ct.Structure):
    _fields_ = [("size", wt.DWORD), ("monitor", wt.RECT), ("work", wt.RECT), ("flags", wt.DWORD)]


class FullscreenDetector:
    def __init__(self):
        self.api = None
        if sys.platform == "win32":
            self.api = ct.WinDLL("user32")
            signatures = {
                "GetForegroundWindow": (wt.HWND, ()),
                "MonitorFromWindow": (wt.HMONITOR, (wt.HWND, wt.DWORD)),
                "GetMonitorInfoW": (wt.BOOL, (wt.HMONITOR, ct.POINTER(MonitorInfo))),
                "GetWindowRect": (wt.BOOL, (wt.HWND, ct.POINTER(wt.RECT))),
                "GetClassNameW": (ct.c_int, (wt.HWND, wt.LPWSTR, ct.c_int)),
                "GetWindowLongW": (ct.c_long, (wt.HWND, ct.c_int)),
            }
            for name, (result, args) in signatures.items():
                function = getattr(self.api, name)
                function.restype, function.argtypes = result, args

    def active_on(self, companion: int) -> bool:
        if not self.api:
            return False
        foreground = self.api.GetForegroundWindow()
        if not foreground or foreground == companion:
            return False
        name = ct.create_unicode_buffer(80)
        self.api.GetClassNameW(foreground, name, len(name))
        if name.value in {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}:
            return False
        style = self.api.GetWindowLongW(foreground, -16)
        if (style & 0x00C00000) == 0x00C00000 and style & 0x01000000:
            return False  # Ordinary maximized window with a caption.
        monitor = self.api.MonitorFromWindow(companion, 2)
        info = MonitorInfo(size=ct.sizeof(MonitorInfo))
        rect = wt.RECT()
        if not self.api.GetMonitorInfoW(monitor, ct.byref(info)):
            return False
        if not self.api.GetWindowRect(foreground, ct.byref(rect)):
            return False
        screen = info.monitor
        return (rect.left <= screen.left + 2 and rect.top <= screen.top + 2
                and rect.right >= screen.right - 2 and rect.bottom >= screen.bottom - 2)
