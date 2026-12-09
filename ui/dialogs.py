from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QVBoxLayout

from locales import tr

STYLE = """
QDialog { background: #281f1d; }
QLabel, QCheckBox { color: #ffedd1; }
QLineEdit, QSpinBox {
    color: #ffedd1; background: #382b27; border: 1px solid #5a4236;
    border-radius: 5px; padding: 4px;
}
QPushButton {
    color: #382415; background: #ffcd62; border: 0;
    padding: 7px 15px; border-radius: 6px;
}
QPushButton:hover { background: #ffe099; }
QPushButton:disabled { background: #5a4236; color: #e5c1a3; }
QProgressBar {
    border: 0; border-radius: 4px; background: #49342d; min-height: 7px; max-height: 7px;
}
QProgressBar::chunk { border-radius: 4px; background: #ffc45c; }
"""


def dialog(parent, title):
    window = QDialog(parent)
    window.setWindowTitle(title)
    window.setStyleSheet(STYLE)
    window.setMinimumWidth(290)
    layout = QVBoxLayout(window)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(10)
    heading = QLabel(title, window)
    heading.setStyleSheet("font-size: 19px; font-weight: 700;")
    heading.setTextFormat(Qt.TextFormat.PlainText)
    layout.addWidget(heading)
    return window, layout


def buttons(window, layout, *, apply=False):
    box = QDialogButtonBox(window)
    close = box.addButton(tr("cancel" if apply else "close"), QDialogButtonBox.ButtonRole.RejectRole)
    close.clicked.connect(window.reject)
    if apply:
        save = box.addButton(tr("apply"), QDialogButtonBox.ButtonRole.AcceptRole)
        save.clicked.connect(window.accept)
    layout.addWidget(box)
