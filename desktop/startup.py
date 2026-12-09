import subprocess
import sys
from pathlib import Path

KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE = "Popo Desktop Companion"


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
        executable = Path(sys.executable)
        pythonw = executable.with_name("pythonw.exe")
        entry = Path(__file__).resolve().parents[1] / "main.py"
        command = subprocess.list2cmdline([str(pythonw if pythonw.exists() else executable), str(entry)])
        winreg.SetValueEx(key, VALUE, 0, winreg.REG_SZ, command)
