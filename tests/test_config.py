from pathlib import Path

import pytest

from branchscope.config import ConfigError, load_config


def test_loads_project_config(project: Path) -> None:
    config = load_config(project)
    assert config.source_roots == ("src", "tests")
    assert config.test_paths == ("tests",)


def test_uses_defaults_when_config_is_absent(tmp_path: Path) -> None:
    config = load_config(tmp_path)
    assert config.source_roots == ()
    assert "tests" in config.test_paths
    assert ".git" in config.exclude


def test_rejects_non_string_array(project: Path) -> None:
    (project / ".branchscope.toml").write_text(
        "[branchscope]\nsource_roots = [1]\n", encoding="utf-8"
    )
    with pytest.raises(ConfigError, match="array of strings"):
        load_config(project)
