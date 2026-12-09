from dataclasses import replace

from PySide6.QtWidgets import QCheckBox, QFormLayout, QLineEdit, QSpinBox

from locales import tr
from ui.dialogs import buttons, dialog


def edit_settings(parent, pet):
    window, layout = dialog(parent, tr("settings"))
    form = QFormLayout()
    name = QLineEdit(pet.name)
    name.setMaxLength(24)
    form.addRow(tr("name"), name)
    inputs = {}
    for key in ("size", "volume", "movement", "speech"):
        numeric = QSpinBox()
        minimum, maximum = (64, 180) if key == "size" else (0, 100)
        numeric.setRange(minimum, maximum)
        numeric.setSuffix(" px" if key == "size" else " %")
        numeric.setValue(getattr(pet.settings, key))
        inputs[key] = numeric
        form.addRow(tr(key), numeric)
    checks = {}
    for key in ("topmost", "quiet", "hide_fullscreen", "startup"):
        check = QCheckBox(tr(key))
        check.setChecked(getattr(pet.settings, key))
        checks[key] = check
        form.addRow(check)
    layout.addLayout(form)
    buttons(window, layout, apply=True)
    accepted = window.exec()
    window.deleteLater()
    if not accepted:
        return None
    values = {key: widget.value() for key, widget in inputs.items()}
    values.update({key: widget.isChecked() for key, widget in checks.items()})
    return name.text().strip() or pet.name, replace(pet.settings, **values)
