"""The texts of both languages."""

import json
from pathlib import Path

FOLDER = Path(__file__).parent.parent / "custom_components/flowers_doner_cloud"


def _keys(value, path: str = "") -> set[str]:
    if not isinstance(value, dict):
        return {path}
    return {key for name, more in value.items() for key in _keys(more, f"{path}/{name}")}


def test_both_languages_have_the_same_texts() -> None:
    """A text missing in one language would show its key."""
    en, pl = (
        json.loads((FOLDER / "translations" / f"{lang}.json").read_text()) for lang in ("en", "pl")
    )
    assert _keys(en) == _keys(pl)


def test_one_version() -> None:
    """The one Home Assistant shows is the one sent."""
    version = json.loads((FOLDER / "manifest.json").read_text())["version"]
    assert f'VERSION = "{version}"' in (FOLDER / "const.py").read_text()
