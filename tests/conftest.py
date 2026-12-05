from pathlib import Path

import pytest


@pytest.fixture
def project(tmp_path: Path) -> Path:
    (tmp_path / "src" / "nebula").mkdir(parents=True)
    (tmp_path / "tests").mkdir()
    (tmp_path / ".branchscope.toml").write_text(
        '[branchscope]\nsource_roots = ["src", "tests"]\ntest_paths = ["tests"]\n',
        encoding="utf-8",
    )
    (tmp_path / "src" / "nebula" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "src" / "nebula" / "engine.py").write_text(
        "def thrust(value):\n    return value * 2\n", encoding="utf-8"
    )
    (tmp_path / "src" / "nebula" / "route.py").write_text(
        "from .engine import thrust\n\ndef route(value):\n    return thrust(value)\n",
        encoding="utf-8",
    )
    (tmp_path / "tests" / "test_route.py").write_text(
        "from nebula.route import route\n\ndef test_route():\n    assert route(2) == 4\n",
        encoding="utf-8",
    )
    return tmp_path
