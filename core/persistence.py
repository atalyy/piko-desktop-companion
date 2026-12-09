import json
import os
import tempfile
from dataclasses import asdict, fields
from pathlib import Path
from time import time

from core.needs import Needs
from core.pet import Pet, Settings

VERSION = 1
OUTFITS = {"plain", "leaf"}
LEGACY_DATA_FOLDER = "Popo Desktop Companion"


class FutureSaveError(ValueError):
    pass


def data_folder() -> Path:
    root = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    return root / "Piko"


def number(value, default, low, high):
    if type(value) in {int, float} and low <= value <= high:
        return value
    return default


def decode(raw: dict) -> Pet:
    if not isinstance(raw, dict) or type(raw.get("version")) is not int:
        raise ValueError("Invalid save envelope")
    if raw["version"] > VERSION:
        raise FutureSaveError
    if raw["version"] != VERSION or not isinstance(raw.get("pet"), dict):
        raise ValueError("Unsupported save envelope")
    data = raw["pet"]
    pet = Pet()
    name = data.get("name")
    if isinstance(name, str):
        pet.name = "".join(ch for ch in name if ch.isprintable()).strip()[:24] or pet.name
    settings = data.get("settings")
    if isinstance(settings, dict):
        for field in fields(Settings):
            default = getattr(pet.settings, field.name)
            value = settings.get(field.name)
            if type(default) is bool:
                value = value if type(value) is bool else default
            else:
                low, high = (64, 180) if field.name == "size" else (0, 100)
                value = int(number(value, default, low, high))
            setattr(pet.settings, field.name, value)
    needs = data.get("needs")
    if isinstance(needs, dict):
        for field in fields(Needs):
            value = number(needs.get(field.name), getattr(pet.needs, field.name), 0, 100)
            setattr(pet.needs, field.name, value)
    pet.age_seconds = number(data.get("age_seconds"), 0, 0, 1e12)
    pet.xp = int(number(data.get("xp"), 0, 0, 1e9))
    pet.last_active = number(data.get("last_active"), pet.last_active, 0, time())
    position = data.get("position")
    if isinstance(position, list) and len(position) == 2:
        if all(type(axis) is int and abs(axis) < 100_000 for axis in position):
            pet.position = tuple(position)
    inventory = data.get("inventory")
    if isinstance(inventory, list):
        valid = {item for item in inventory if isinstance(item, str) and item in OUTFITS}
        pet.inventory = sorted(valid | {"plain"})
    if isinstance(data.get("outfit"), str) and data["outfit"] in pet.inventory:
        pet.outfit = data["outfit"]
    return pet


def atomic_write(path: Path, content: bytes) -> None:
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=".piko-")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


class SaveStore:
    def __init__(self, folder: Path):
        self.folder = folder
        self.path = folder / "pet.json"
        self.backup = folder / "pet.backup.json"

    def migrate_legacy(self, legacy_folder: Path) -> None:
        """Import a legacy save while both application locks are held."""
        for path in (self.path, self.backup):
            try:
                path.stat()
            except FileNotFoundError:
                continue
            return

        legacy = SaveStore(legacy_folder)
        found = False
        for path in (legacy.path, legacy.backup):
            try:
                content = path.read_bytes()
            except FileNotFoundError:
                continue
            found = True
            try:
                raw = json.loads(content)
                decode(raw)
            except FutureSaveError:
                raise
            except (ValueError, RecursionError):
                continue
            if raw["pet"].get("name") == "Popo":
                raw["pet"]["name"] = Pet().name
                content = json.dumps(raw, ensure_ascii=False, indent=2).encode("utf-8")
            atomic_write(self.path, content)
            return
        if found:
            raise OSError("No readable legacy save")

    def load(self, now: float | None = None) -> Pet:
        now = time() if now is None else now
        for path in (self.path, self.backup):
            try:
                pet = decode(json.loads(path.read_bytes()))
            except FutureSaveError:
                raise
            except (FileNotFoundError, ValueError, RecursionError):
                continue
            elapsed = max(0, now - pet.last_active)
            pet.age_seconds += elapsed
            pet.needs.advance(elapsed, offline=True)
            pet.last_active = now
            return pet
        return Pet(last_active=now)

    def save(self, pet: Pet) -> None:
        content = json.dumps({"version": VERSION, "pet": asdict(pet)}, ensure_ascii=False,
                             allow_nan=False, indent=2).encode("utf-8")
        self.folder.mkdir(parents=True, exist_ok=True)
        try:
            previous = self.path.read_bytes()
            decode(json.loads(previous))
        except FutureSaveError:
            raise
        except (FileNotFoundError, ValueError, RecursionError):
            pass
        else:
            atomic_write(self.backup, previous)
        atomic_write(self.path, content)
