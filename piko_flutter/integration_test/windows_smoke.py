"""Exercise the release overlay from another process on an interactive desktop."""

import argparse
import ctypes as ct
import json
import math
import subprocess
import tempfile
import time
from ctypes import wintypes as wt
from pathlib import Path


user32 = ct.WinDLL("user32", use_last_error=True)
for name, result, arguments in (
    ("FindWindowW", wt.HWND, (wt.LPCWSTR, wt.LPCWSTR)),
    ("IsWindowVisible", wt.BOOL, (wt.HWND,)),
    ("GetForegroundWindow", wt.HWND, ()),
    ("GetWindowThreadProcessId", wt.DWORD, (wt.HWND, ct.POINTER(wt.DWORD))),
    ("GetWindowRect", wt.BOOL, (wt.HWND, ct.POINTER(wt.RECT))),
    ("GetDpiForWindow", wt.UINT, (wt.HWND,)),
    ("GetWindowLongW", ct.c_long, (wt.HWND, ct.c_int)),
    ("WindowFromPoint", wt.HWND, (wt.POINT,)),
    ("PostMessageW", wt.BOOL, (wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)),
    ("SetProcessDpiAwarenessContext", wt.BOOL, (ct.c_void_p,)),
):
    function = getattr(user32, name)
    function.restype = result
    function.argtypes = arguments


def wait_until(probe, label, timeout=20):
    deadline = time.perf_counter() + timeout
    while time.perf_counter() < deadline:
        if value := probe():
            return value
        time.sleep(.025)
    raise AssertionError(label)


def find_overlay(pid):
    window = user32.FindWindowW("PikoFlutterOverlay", "Piko")
    if window:
        owner = wt.DWORD()
        user32.GetWindowThreadProcessId(window, ct.byref(owner))
        if owner.value == pid and user32.IsWindowVisible(window):
            return window
    return 0


def smoke(executable, seconds):
    with tempfile.TemporaryDirectory(prefix="piko-flutter-smoke-") as folder:
        save = Path(folder, "pet.json")
        save.write_text(json.dumps({"version": 1, "pet": {
            "settings": {
                "volume": 0, "speech": 0, "movement": 0,
                "quiet": True, "hide_fullscreen": False,
            },
            "last_active": time.time(),
        }}), encoding="utf-8")
        foreground = user32.GetForegroundWindow()
        start = time.perf_counter()
        process = subprocess.Popen([str(executable), f"--data-dir={folder}"], cwd=folder)
        overlay = None
        try:
            overlay = wait_until(lambda: find_overlay(process.pid), "Release overlay did not appear")
            startup = time.perf_counter() - start
            after = user32.GetForegroundWindow()
            owner = wt.DWORD()
            if after:
                user32.GetWindowThreadProcessId(after, ct.byref(owner))
            assert owner.value != process.pid, f"Piko took foreground focus ({foreground} → {after})"
            style = user32.GetWindowLongW(overlay, -20)
            required = 0x00080000 | 0x08000000 | 0x00000080 | 0x00000008
            assert style & required == required, f"Extended styles: {style:#x}"
            rect = wt.RECT()
            assert user32.GetWindowRect(overlay, ct.byref(rect))
            dpi = user32.GetDpiForWindow(overlay)
            assert (rect.right - rect.left, rect.bottom - rect.top) == (
                math.ceil(134 * dpi / 96), math.ceil(161 * dpi / 96),
            ), f"Overlay is the wrong size at {dpi} DPI"
            transparent = wt.POINT(rect.left + 2, rect.top + 2)
            character = wt.POINT((rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2)
            wait_until(lambda: user32.WindowFromPoint(character) == overlay,
                       "Body pixel missed the composited overlay", timeout=3)
            assert user32.WindowFromPoint(transparent) != overlay, "Transparent pixel consumed input"
            if seconds:
                benchmark(process.pid, seconds, startup)
            assert user32.PostMessageW(overlay, 0x0203, 1, 0), "Double-click dispatch failed"
            assert user32.PostMessageW(overlay, 0x0202, 0, 0), "Double-click release failed"
            controls = user32.FindWindowW("FLUTTER_RUNNER_WIN32_WINDOW", "Piko")
            assert controls, "Controls window was not created"
            wait_until(lambda: user32.IsWindowVisible(controls), "Status panel did not open")
            assert user32.PostMessageW(controls, 0x0010, 0, 0), "Panel close dispatch failed"
            wait_until(lambda: not user32.IsWindowVisible(controls), "Status panel did not close")
            assert user32.PostMessageW(overlay, 0x800C, 1, 0x0202), "Tray toggle dispatch failed"
            wait_until(lambda: not user32.IsWindowVisible(overlay), "Tray did not hide overlay")
            assert user32.PostMessageW(overlay, 0x800C, 1, 0x0202), "Tray toggle dispatch failed"
            wait_until(lambda: user32.IsWindowVisible(overlay), "Tray did not restore overlay")
            assert user32.PostMessageW(overlay, 0x0201, 1, 0), "Click down dispatch failed"
            assert user32.PostMessageW(overlay, 0x0202, 0, 0), "Click up dispatch failed"
            time.sleep(1.25)
            assert user32.PostMessageW(overlay, 0x0010, 0, 0), "Close dispatch failed"
            try:
                assert process.wait(timeout=8) == 0
            except subprocess.TimeoutExpired as error:
                state = json.loads(save.read_text(encoding="utf-8"))["pet"]
                raise AssertionError(
                    f"Graceful exit timed out (overlay visible={bool(user32.IsWindowVisible(overlay))}, "
                    f"saved XP={state.get('xp')})"
                ) from error
            state = json.loads(save.read_text(encoding="utf-8"))["pet"]
            assert state["xp"] == 1, f"Click care did not persist: {state['xp']}"
            assert state["position"], "Position did not persist"
            print(f"PASS overlay, tray, controls and save ({dpi} DPI, startup {startup:.3f}s)")
        finally:
            if process.poll() is None:
                if overlay:
                    user32.PostMessageW(overlay, 0x0010, 0, 0)
                    try:
                        process.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        pass
                if process.poll() is None:
                    process.terminate()
                    process.wait(timeout=5)


def benchmark(pid, seconds, startup):
    command = f"""
    $ErrorActionPreference = 'Stop'
    $p = Get-Process -Id {pid}
    $initial = $p.TotalProcessorTime.TotalSeconds
    $timer = [Diagnostics.Stopwatch]::StartNew()
    $gpu = @()
    $ram = @()
    while ($timer.Elapsed.TotalSeconds -lt {seconds}) {{
        try {{
            $engines = Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine -Filter "Name LIKE 'pid[_]{pid}[_]%'" -ErrorAction Stop
            $sample = ($engines | Measure-Object UtilizationPercentage -Maximum).Maximum
            if ($null -ne $sample) {{ $gpu += $sample }}
        }} catch {{}}
        $p.Refresh()
        $ram += $p.WorkingSet64
        Start-Sleep -Milliseconds 850
    }}
    $p.Refresh()
    [pscustomobject]@{{
      wall_seconds = $timer.Elapsed.TotalSeconds
      startup_seconds = {startup:.6f}
      one_logical_cpu_percent = 100 * ($p.TotalProcessorTime.TotalSeconds - $initial) / $timer.Elapsed.TotalSeconds
      average_working_set_mib = ($ram | Measure-Object -Average).Average / 1MB
      peak_working_set_mib = $p.PeakWorkingSet64 / 1MB
      max_sampled_gpu_engine_percent = ($gpu | Measure-Object -Maximum).Maximum
      gpu_engine_samples = $gpu.Count
    }} | ConvertTo-Json
    """
    subprocess.run(["powershell.exe", "-NoProfile", "-Command", command], check=True)


def python_baseline(executable, repo, seconds):
    """Run the Python companion with an isolated store and the same idle settings."""
    source = """
import sys
import os
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from core.persistence import SaveStore
from core.pet import Pet
from desktop.companion import Companion

app = QApplication([])
app.setQuitOnLastWindowClosed(False)
pet = Pet()
pet.settings.volume = pet.settings.speech = pet.settings.movement = 0
pet.settings.quiet = True
pet.settings.hide_fullscreen = False
companion = Companion(app, SaveStore(Path(sys.argv[1])), pet)
root = Path(sys.argv[1])
(root / "ready").write_text(str(os.getpid()), encoding="ascii")
timer = QTimer()
timer.timeout.connect(lambda: app.quit() if (root / "stop").exists() else None)
timer.start(200)
sys.exit(app.exec())
"""
    with tempfile.TemporaryDirectory(prefix="piko-python-benchmark-") as folder:
        start = time.perf_counter()
        process = subprocess.Popen([str(executable), "-c", source, folder], cwd=repo)
        root = Path(folder)
        try:
            ready = root / "ready"
            pid = wait_until(lambda: ready.read_text(encoding="ascii") if ready.exists() else None,
                             "Python overlay did not appear")
            startup = time.perf_counter() - start
            print("Python/PySide6 baseline", flush=True)
            benchmark(int(pid), seconds, startup)
        finally:
            if process.poll() is None:
                (root / "stop").touch()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.terminate()
                    process.wait(timeout=5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("--seconds", type=int, default=0)
    parser.add_argument("--python-baseline", type=Path)
    args = parser.parse_args()
    user32.SetProcessDpiAwarenessContext(ct.c_void_p(-4))
    smoke(args.executable.resolve(strict=True), args.seconds)
    if args.python_baseline and args.seconds:
        python_baseline(args.python_baseline.resolve(strict=True), Path(__file__).resolve().parents[2], args.seconds)
