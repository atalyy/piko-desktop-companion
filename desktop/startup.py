import subprocess
import sys
from pathlib import Path

KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE = "Piko Desktop Companion"
LEGACY_VALUE = "Popo Desktop Companion"


def startup_command() -> str:
    executable = Path(sys.executable)
    if getattr(sys, "frozen", False):
        return subprocess.list2cmdline([str(executable)])
    pythonw = executable.with_name("pythonw.exe")
    entry = Path(__file__).resolve().parents[1] / "main.py"
    return subprocess.list2cmdline([str(pythonw if pythonw.exists() else executable), str(entry)])


def apply_startup(enabled: bool) -> None:
    if sys.platform != "win32":
        return
    import winreg

    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, KEY, 0, winreg.KEY_SET_VALUE) as key:
        if not enabled:
            try:
                winreg.DeleteValue(key, VALUE)
            except FileNotFoundError:
                pass
            return
        winreg.SetValueEx(key, VALUE, 0, winreg.REG_SZ, startup_command())


def migrate_legacy_startup(enabled: bool) -> None:
    if sys.platform != "win32":
        return
    import winreg

    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY, 0, winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE)
    except FileNotFoundError:
        return
    with key:
        try:
            winreg.QueryValueEx(key, LEGACY_VALUE)
        except FileNotFoundError:
            return
        if enabled:
            try:
                winreg.QueryValueEx(key, VALUE)
            except FileNotFoundError:
                winreg.SetValueEx(key, VALUE, 0, winreg.REG_SZ, startup_command())
        winreg.DeleteValue(key, LEGACY_VALUE)
