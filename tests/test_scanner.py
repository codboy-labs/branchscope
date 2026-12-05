from pathlib import Path

from branchscope.config import load_config
from branchscope.scanner import scan_repository


def test_resolves_relative_and_absolute_imports(project: Path) -> None:
    graph = scan_repository(project, load_config(project))
    assert graph.nodes["nebula.route"].dependencies == ("nebula.engine",)
    assert graph.nodes["test_route"].dependencies == ("nebula.route",)


def test_marks_tests_and_ignores_excluded_directories(project: Path) -> None:
    (project / "src" / ".venv").mkdir()
    (project / "src" / ".venv" / "hidden.py").write_text(
        "import nebula.engine\n", encoding="utf-8"
    )
    graph = scan_repository(project, load_config(project))
    assert graph.nodes["test_route"].is_test
    assert "hidden" not in graph.nodes


def test_keeps_going_after_syntax_error(project: Path) -> None:
    bad_file = project / "src" / "nebula" / "broken.py"
    bad_file.write_text("def unfinished(:\n", encoding="utf-8")
    graph = scan_repository(project, load_config(project))
    assert "nebula.broken" in graph.nodes
    assert graph.nodes["nebula.broken"].syntax_error
    assert any(item.path == "src/nebula/broken.py" for item in graph.diagnostics)


def test_rejects_source_root_outside_project(project: Path) -> None:
    (project / ".branchscope.toml").write_text(
        '[branchscope]\nsource_roots = ["../outside"]\n', encoding="utf-8"
    )
    try:
        scan_repository(project, load_config(project))
    except ValueError as exc:
        assert "stay inside the project" in str(exc)
    else:
        raise AssertionError("an external source root should be rejected")
