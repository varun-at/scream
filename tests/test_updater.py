import tomllib
from pathlib import Path

from scream import __version__, updater


def test_version_compare():
    assert updater._ver("0.10.0") > updater._ver("0.9.9")
    assert updater._ver("v1.0.0") == (1, 0, 0)


def test_version_matches_pyproject():
    data = tomllib.loads((Path(__file__).parent.parent / "pyproject.toml").read_text())
    assert data["tool"]["poetry"]["version"] == __version__


def test_not_packaged_in_dev():
    assert updater.app_path() is None
