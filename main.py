import sys

from PySide6.QtCore import QLockFile
from PySide6.QtWidgets import QApplication, QMessageBox

from core.persistence import FutureSaveError, SaveStore, data_folder
from desktop.companion import Companion
from locales import tr


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(tr("app"))
    app.setQuitOnLastWindowClosed(False)

    folder = data_folder()
    try:
        folder.mkdir(parents=True, exist_ok=True)
        lock = QLockFile(str(folder / "popo.lock"))
        lock.setStaleLockTime(0)
        if not lock.tryLock(0):
            if lock.error() == QLockFile.LockError.LockFailedError:
                return 0
            raise OSError(tr("load_error"))
        store = SaveStore(folder)
        pet = store.load()
    except FutureSaveError:
        QMessageBox.critical(None, tr("app"), tr("future_save"))
        return 1
    except OSError:
        QMessageBox.critical(None, tr("app"), tr("load_error"))
        return 1

    companion = Companion(app, store, pet)
    result = app.exec()
    lock.unlock()
    return result


if __name__ == "__main__":
    sys.exit(main())
