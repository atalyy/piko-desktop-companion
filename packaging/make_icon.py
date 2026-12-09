"""Render Piko into a Windows ICO with multiple PNG frames."""

import os
import struct
import sys
from pathlib import Path

from PySide6.QtCore import QByteArray, QBuffer, QIODevice, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.state_machine import State
from rendering.animator import Pose
from rendering.character import Character


def render_frame(character: Character, size: int) -> bytes:
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    scale = size / 130
    painter.translate(-2 * scale, 3 * scale)
    character.draw(painter, Pose(), State.IDLE, 0, 0, scale=scale, dpr=1)
    painter.end()
    png = QByteArray()
    buffer = QBuffer(png)
    if not buffer.open(QIODevice.OpenModeFlag.WriteOnly) or not image.save(buffer, "PNG"):
        raise OSError("Could not encode the Piko icon")
    return bytes(png)


def main() -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication([])
    character = Character()
    sizes = (16, 24, 32, 48, 64, 128, 256)
    offset = 6 + 16 * len(sizes)
    directory = bytearray(struct.pack("<HHH", 0, 1, len(sizes)))
    frames = []
    for size in sizes:
        png = render_frame(character, size)
        dimension = size % 256
        directory += struct.pack("<BBBBHHII", dimension, dimension, 0, 0, 1, 32, len(png), offset)
        frames.append(png)
        offset += len(png)
    path = ROOT / "assets" / "piko.ico"
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(directory + b"".join(frames))


if __name__ == "__main__":
    main()
