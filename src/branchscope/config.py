from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any


DEFAULT_EXCLUDES = (
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    ".tox",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    "__pycache__",
    "build",
    "dist",
    "node_modules",
)
DEFAULT_TEST_PATHS = ("tests", "test")
CONFIG_NAME = ".branchscope.toml"


class ConfigError(ValueError):
    """Raised when BranchScope configuration is invalid."""


@dataclass(frozen=True, slots=True)
class Config:
    source_roots: tuple[str, ...] = ()
    test_paths: tuple[str, ...] = DEFAULT_TEST_PATHS
    exclude: tuple[str, ...] = DEFAULT_EXCLUDES


def _string_list(section: dict[str, Any], key: str, default: tuple[str, ...]) -> tuple[str, ...]:
    value = section.get(key, list(default))
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ConfigError(f"'{key}' must be an array of strings")
    return tuple(value)


def load_config(root: Path) -> Config:
    path = root / CONFIG_NAME
    if not path.exists():
        return Config()
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ConfigError(f"could not read {CONFIG_NAME}: {exc}") from exc

    section = data.get("branchscope", data)
    if not isinstance(section, dict):
        raise ConfigError("the [branchscope] section must be a table")
    return Config(
        source_roots=_string_list(section, "source_roots", ()),
        test_paths=_string_list(section, "test_paths", DEFAULT_TEST_PATHS),
        exclude=_string_list(section, "exclude", DEFAULT_EXCLUDES),
    )
