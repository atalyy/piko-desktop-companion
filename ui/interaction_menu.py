from PySide6.QtWidgets import QLabel, QPushButton, QMenu

from locales import tr
from ui.dialogs import buttons, dialog


def interaction_menu(overlay, handle, show_status, wardrobe, settings, quit_app):
    menu = QMenu(overlay)
    menu.setStyleSheet("""
    QMenu { color: #ffedd1; background: #281f1d; border: 1px solid #65483b; padding: 5px; }
    QMenu::item { padding: 6px 20px; border-radius: 4px; }
    QMenu::item:selected { background: #ffcd62; color: #382415; }
    QMenu::separator { height: 1px; background: #65483b; margin: 4px 10px; }
    """)
    for action in ("feed", "love", "play", "clean", "sleep"):
        menu.addAction(tr(action), lambda checked=False, key=action: handle(key))
    menu.addSeparator()
    menu.addAction(tr("status"), show_status)
    menu.addAction(tr("wardrobe"), wardrobe)
    menu.addAction(tr("settings"), settings)
    menu.addSeparator()
    menu.addAction(tr("quit"), quit_app)
    return menu


def choose_outfit(parent, pet):
    window, layout = dialog(parent, tr("wardrobe"))
    choice = pet.outfit

    def pick(value):
        nonlocal choice
        choice = value
        window.accept()

    for value in pet.inventory:
        item = QPushButton(tr(value))
        item.setCheckable(True)
        item.setChecked(value == pet.outfit)
        item.clicked.connect(lambda checked, key=value: pick(key))
        layout.addWidget(item)
    if "leaf" not in pet.inventory:
        layout.addWidget(QLabel(tr("locked_leaf")))
    buttons(window, layout)
    window.exec()
    window.deleteLater()
    return choice
