from dataclasses import fields

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QGridLayout, QLabel, QProgressBar

from locales import tr
from ui.dialogs import buttons, dialog


def show_status(parent, pet):
    window, layout = dialog(parent, pet.name)
    details = QLabel()
    layout.addWidget(details)
    grid = QGridLayout()
    grid.setVerticalSpacing(8)
    bars = {}
    for row, field in enumerate(fields(pet.needs)):
        bar = QProgressBar()
        bar.setTextVisible(False)
        bar.setAccessibleName(tr(field.name))
        value = QLabel()
        bars[field.name] = (bar, value)
        grid.addWidget(QLabel(tr(field.name)), row, 0)
        grid.addWidget(bar, row, 1)
        grid.addWidget(value, row, 2)
    layout.addLayout(grid)
    buttons(window, layout)

    def refresh():
        details.setText(tr("age_xp").format(days=int(pet.age_seconds / 86400), xp=pet.xp))
        for key, (bar, label) in bars.items():
            current = round(getattr(pet.needs, key))
            bar.setValue(current)
            label.setText(str(current))

    timer = QTimer(window)
    timer.timeout.connect(refresh)
    refresh()
    timer.start(1000)
    window.exec()
    timer.stop()
    window.deleteLater()
