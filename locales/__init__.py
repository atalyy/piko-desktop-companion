import json
from pathlib import Path

_MESSAGES = json.loads(Path(__file__).with_name("tr.json").read_text(encoding="utf-8"))


def tr(key: str) -> str:
    return _MESSAGES[key]
