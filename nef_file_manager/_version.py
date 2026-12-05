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


def read_version() -> str:
    """Installed package metadata if present, else pyproject.toml of a source checkout."""
    installed = _installed_version()
    if installed:
        return installed
    try:
        return tomllib.loads(PYPROJECT.read_text())["project"]["version"]
    except (OSError, KeyError, tomllib.TOMLDecodeError):
        return "0+unknown"
