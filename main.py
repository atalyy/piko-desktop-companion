import sys
from pathlib import Path

from PySide6.QtCore import QLockFile
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from core.persistence import LEGACY_DATA_FOLDER, FutureSaveError, SaveStore, data_folder
from desktop.companion import Companion
from desktop.startup import migrate_legacy_startup
from locales import tr


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(tr("app"))
    app.setWindowIcon(QIcon(str(Path(__file__).with_name("assets") / "piko.ico")))
    app.setQuitOnLastWindowClosed(False)

    folder = data_folder()
    legacy_folder = folder.with_name(LEGACY_DATA_FOLDER)
    locks = []
    try:
        folder.mkdir(parents=True, exist_ok=True)
        lock_paths = [folder / "piko.lock"]
        if legacy_folder.is_dir():
            lock_paths.append(legacy_folder / "popo.lock")
        for path in lock_paths:
            lock = QLockFile(str(path))
            lock.setStaleLockTime(0)
            if not lock.tryLock(0):
                if lock.error() == QLockFile.LockError.LockFailedError:
                    return 0
                raise OSError(tr("load_error"))
            locks.append(lock)
        store = SaveStore(folder)
        store.migrate_legacy(legacy_folder)
        pet = store.load()
    except FutureSaveError:
        QMessageBox.critical(None, tr("app"), tr("future_save"))
        return 1
    except OSError:
        QMessageBox.critical(None, tr("app"), tr("load_error"))
        return 1
    else:
        companion = Companion(app, store, pet)
        try:
            migrate_legacy_startup(pet.settings.startup)
        except OSError:
            QMessageBox.warning(companion.overlay, tr("app"), tr("startup_error"))
        return app.exec()
    finally:
        for lock in reversed(locks):
            lock.unlock()


if __name__ == "__main__":
    sys.exit(main())
