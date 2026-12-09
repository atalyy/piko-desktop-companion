"""Measure the displayed Windows overlay during a fixed idle interval."""

import argparse
import os
import tempfile
from pathlib import Path
from time import monotonic, process_time

from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication

from core.persistence import SaveStore
from core.pet import Pet
from desktop.companion import Companion


def delay(milliseconds):
    loop = QEventLoop()
    QTimer.singleShot(milliseconds, loop.quit)
    loop.exec()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=int, default=30)
    parser.add_argument("--preview", type=Path, help="Save a transparent capture of Popo")
    args = parser.parse_args()
    if args.seconds < 1:
        parser.error("--seconds must be positive")
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    if app.platformName() != "windows":
        parser.error("The native Windows Qt platform is required")
    with tempfile.TemporaryDirectory() as folder:
        pet = Pet()
        pet.settings.hide_fullscreen = False
        pet.settings.speech = 0
        companion = Companion(app, SaveStore(Path(folder)), pet)
        companion.behavior.next_move = monotonic() + args.seconds + 20
        companion.behavior.next_curiosity = companion.behavior.next_move
        delay(1400)
        if args.preview and not companion.overlay.grab().save(str(args.preview)):
            raise RuntimeError("Could not save preview")
        begin_wall, begin_cpu = monotonic(), process_time()
        delay(args.seconds * 1000)
        elapsed, cpu = monotonic() - begin_wall, process_time() - begin_cpu
        logical = os.cpu_count() or 1
        screen = companion.overlay.screen()
        print(f"Wall: {elapsed:.2f}s, process CPU: {cpu:.3f}s, logical CPUs: {logical}")
        print(f"One logical CPU: {100 * cpu / elapsed:.3f}%; machine: {100 * cpu / elapsed / logical:.3f}%")
        print(f"Screens: {len(app.screens())}; overlay DPR: {screen.devicePixelRatio():.2f}")
        companion.close()


if __name__ == "__main__":
    main()
