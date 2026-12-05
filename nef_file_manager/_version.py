"""Package version, with pyproject.toml as the single source of truth."""
import tomllib
from importlib import metadata
from pathlib import Path
from typing import Optional

PYPROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"


def _installed_version() -> Optional[str]:
    try:
        return metadata.version("nef-file-manager")
    except metadata.PackageNotFoundError:
        return None


def _checkout_version() -> Optional[str]:
    """Version from the pyproject.toml next to this package, if it is this project's."""
    try:
        project = tomllib.loads(PYPROJECT.read_text())["project"]
    except (OSError, KeyError, tomllib.TOMLDecodeError):
        return None
    if project.get("name") != "nef-file-manager":
        return None
    return project.get("version")


def read_version() -> str:
    """The source checkout's pyproject.toml if running from one, else installed metadata.

    The checkout wins so that a stale installed copy elsewhere on sys.path cannot
    misreport the code that is actually running.
    """
    return _checkout_version() or _installed_version() or "0+unknown"
