"""Exercise the two release executables on an interactive Windows desktop."""

import argparse
import ctypes as ct
import hashlib
import json
import os
import subprocess
import tempfile
import time
import winreg
from ctypes import wintypes as wt
from pathlib import Path

import pefile
from PyInstaller.archive.readers import CArchiveReader

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
UNINSTALL_KEY = (
    r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
    r"\{D6078B54-57A4-420F-BFB6-3EC73920B7A1}_is1"
)
SAVE_FOLDER = "Piko"
LEGACY_SAVE_FOLDER = "Popo Desktop Companion"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
STARTUP_NAME = "Piko Desktop Companion"
LEGACY_STARTUP_NAME = "Popo Desktop Companion"


def wait_for(condition, message, timeout=25):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        result = condition()
        if result:
            return result
        time.sleep(.1)
    raise RuntimeError(message)


def windows_folder(folder_id):
    path = ct.create_unicode_buffer(260)
    if ct.windll.shell32.SHGetFolderPathW(None, folder_id, None, 0, path) != 0:
        raise OSError(f"Cannot resolve Windows folder {folder_id}")
    return Path(path.value)


def installed_in_registry():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY):
            return True
    except FileNotFoundError:
        return False


def overlay_thread(pid):
    api = ct.WinDLL("user32")
    callback_type = ct.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    api.EnumWindows.argtypes = (callback_type, wt.LPARAM)
    api.GetWindowThreadProcessId.argtypes = (wt.HWND, ct.POINTER(wt.DWORD))
    api.GetWindowThreadProcessId.restype = wt.DWORD
    api.GetWindowLongW.argtypes = (wt.HWND, ct.c_int)
    api.GetWindowLongW.restype = ct.c_long
    api.IsWindowVisible.argtypes = (wt.HWND,)
    api.IsWindowVisible.restype = wt.BOOL
    threads = []

    @callback_type
    def visit(window, _):
        owner = wt.DWORD()
        thread = api.GetWindowThreadProcessId(window, ct.byref(owner))
        style = api.GetWindowLongW(window, -20)
        if owner.value == pid and style & 0x00080000 and style & 0x00000080 and api.IsWindowVisible(window):
            threads.append(thread)
        return True

    api.EnumWindows(visit, 0)
    return threads[0] if threads else None


def quit_window_thread(thread):
    post = ct.windll.user32.PostThreadMessageW
    post.argtypes = (wt.DWORD, wt.UINT, wt.WPARAM, wt.LPARAM)
    if not post(thread, 0x0012, 0, 0):  # WM_QUIT
        raise OSError("Could not close the Piko UI thread")


def verify_executable(executable, *, x64):
    with pefile.PE(str(executable)) as image:
        assert image.OPTIONAL_HEADER.Subsystem == 2, executable
        if x64:
            assert image.FILE_HEADER.Machine == 0x8664, executable
        version = (ROOT / "VERSION").read_text().strip()
        actual = image.VS_FIXEDFILEINFO[0]
        parts = (actual.FileVersionMS >> 16, actual.FileVersionMS & 0xFFFF, actual.FileVersionLS >> 16)
        assert ".".join(map(str, parts)) == version, executable
        assert any(entry.id == pefile.RESOURCE_TYPE["RT_GROUP_ICON"]
                   for entry in image.DIRECTORY_ENTRY_RESOURCE.entries), executable


def smoke_application(executable, work, *, migrate=False):
    local = work / "AppData"
    save = local / SAVE_FOLDER / "pet.json"
    seed = local / (LEGACY_SAVE_FOLDER if migrate else SAVE_FOLDER) / "pet.json"
    seed.parent.mkdir(parents=True)
    settings = {"hide_fullscreen": False, "speech": 0, "startup": migrate}
    data = {"settings": settings, "inventory": ["plain", "leaf"], "outfit": "leaf", "xp": 17}
    if migrate:
        data["name"] = "Popo"
    original = json.dumps({"version": 1, "pet": data}).encode("utf-8")
    seed.write_bytes(original)
    env = dict(os.environ, LOCALAPPDATA=str(local))
    for name in ("PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV", "QT_QPA_PLATFORM"):
        env.pop(name, None)
    env["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")

    def find_overlay():
        lock = save.with_name("piko.lock")
        if process.poll() is not None:
            raise RuntimeError(f"{executable.name} quit with exit code {process.returncode}")
        try:
            pid = int(lock.read_text().splitlines()[0])
        except (FileNotFoundError, IndexError, ValueError):
            return None
        return overlay_thread(pid)

    with subprocess.Popen([str(executable)], cwd=work, env=env) as process:
        try:
            thread = wait_for(find_overlay, f"{executable.name} did not show its transparent window")
            quit_window_thread(thread)
            assert process.wait(timeout=15) == 0
        finally:
            if process.poll() is None:
                process.terminate()
    payload = json.loads(save.read_text(encoding="utf-8"))["pet"]
    assert payload["name"] == "Piko" and payload["position"] is not None
    assert payload["xp"] == 17 and payload["outfit"] == "leaf"
    assert payload["settings"]["startup"] == migrate
    if migrate:
        assert seed.read_bytes() == original
    print(f"{executable.name}: native transparent overlay, GUI subsystem, AppData save")
    return save


def verify_release_assets():
    sums = (DIST / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines()
    for name in ("Piko-Portable.exe", "Piko-Setup.exe"):
        path = DIST / name
        verify_executable(path, x64=name == "Piko-Portable.exe")
        with path.open("rb") as stream:
            checksum = hashlib.file_digest(stream, "sha256").hexdigest()
        assert f"{checksum}  {name}" in sums

    archive = CArchiveReader(str(DIST / "Piko-Portable.exe"))
    names = {name.replace("\\", "/") for name in archive.toc}
    assert {"assets/piko.ico", "locales/tr.json"} <= names
    assert any(name.endswith("/qwindows.dll") for name in names)
    assert not any(Path(name).name.lower() in {"pet.json", "pet.backup.json", "piko.lock", "popo.lock",
                                              "piko-reference.png", "piko-reference-clean.png"}
                   for name in names)
    print("Release hashes, version, executable icons and archive contents verified")


def read_startup(key, name):
    try:
        return winreg.QueryValueEx(key, name)[0]
    except FileNotFoundError:
        return None


def smoke_installer(work, legacy_setup=None):
    directory = work / "Piko Test Install"
    links = (
        windows_folder(0x10) / "Piko.lnk",
        windows_folder(0x02) / "Piko.lnk",
    )
    legacy_links = (
        windows_folder(0x10) / "Popo.lnk",
        windows_folder(0x02) / "Popo Desktop Companion.lnk",
    )
    if installed_in_registry() or any(link.exists() for link in (*links, *legacy_links)):
        raise RuntimeError("An existing installation or shortcut would overlap with the test")
    flags = ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"]
    install = [*flags, "/SP-", "/TASKS=desktopicon", f"/DIR={directory}"]
    uninstall = directory / "unins000.exe"
    executable = directory / "Piko.exe"
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0,
                            winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as key:
        if any(read_startup(key, name) is not None for name in (STARTUP_NAME, LEGACY_STARTUP_NAME)):
            raise RuntimeError("An existing startup entry would overlap with the test")
        try:
            if legacy_setup:
                subprocess.run([str(legacy_setup), *install], check=True, timeout=90)
                assert installed_in_registry() and all(link.is_file() for link in legacy_links)
                old_executable = directory / "Popo.exe"
                assert old_executable.is_file()
                winreg.SetValueEx(key, LEGACY_STARTUP_NAME, 0, winreg.REG_SZ, f'"{old_executable}"')
                upgrade = [*flags, "/SP-"]  # Use the original install folder and shortcut tasks.
            else:
                upgrade = install
            subprocess.run([str(DIST / "Piko-Setup.exe"), *upgrade], check=True, timeout=90)
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY) as installed:
                assert winreg.QueryValueEx(installed, "DisplayName")[0].startswith("Piko")
                assert Path(winreg.QueryValueEx(installed, "InstallLocation")[0]) == directory
            assert all(link.is_file() for link in links)
            assert not any(link.exists() for link in legacy_links)
            assert not (directory / "Popo.exe").exists()
            verify_executable(executable, x64=True)
            if legacy_setup:
                assert read_startup(key, LEGACY_STARTUP_NAME) is None
                assert read_startup(key, STARTUP_NAME).strip('"') == str(executable)
            else:
                winreg.SetValueEx(key, STARTUP_NAME, 0, winreg.REG_SZ, f'"{executable}"')
            save = smoke_application(Path(read_startup(key, STARTUP_NAME).strip('"')), work,
                                     migrate=legacy_setup is not None)
        finally:
            try:
                if uninstall.is_file():
                    subprocess.run([str(uninstall), *flags], check=True, timeout=60)
                    # The uninstaller can continue in a child after its launcher exits.
                    wait_for(lambda: not installed_in_registry() and not executable.exists()
                             and read_startup(key, STARTUP_NAME) is None,
                             "The uninstaller left a registry entry or executable")
            finally:
                for name in (STARTUP_NAME, LEGACY_STARTUP_NAME):
                    if read_startup(key, name) is not None:
                        winreg.DeleteValue(key, name)
    wait_for(lambda: not installed_in_registry() and not any(link.exists() for link in (*links, *legacy_links))
             and not executable.exists(), "The uninstaller left installation entries")
    assert save.is_file(), "Uninstall removed the save"
    scenario = "v0.1.0 upgrade" if legacy_setup else "clean installation"
    print(f"Piko-Setup.exe: {scenario}, shortcuts, startup command, uninstall and preserved save")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--legacy-setup", type=Path, help="Published v0.1.0 installer for the upgrade test")
    legacy_setup = parser.parse_args().legacy_setup
    if legacy_setup:
        legacy_setup = legacy_setup.resolve(strict=True)
    verify_release_assets()
    with tempfile.TemporaryDirectory(prefix="piko-release-") as folder:
        work = Path(folder)
        for scenario in ("portable", "fresh", "upgrade"):
            (work / scenario).mkdir()
        smoke_application(DIST / "Piko-Portable.exe", work / "portable")
        smoke_installer(work / "fresh")
        if legacy_setup:
            smoke_installer(work / "upgrade", legacy_setup)


if __name__ == "__main__":
    main()
