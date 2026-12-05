from pathlib import Path

from branchscope.analysis import analyze_impact
from branchscope.config import load_config
from branchscope.scanner import scan_repository


def test_follows_reverse_dependencies_to_tests(project: Path) -> None:
    graph = scan_repository(project, load_config(project))
    report = analyze_impact(graph, ["src/nebula/engine.py"])
    assert report.changed_modules == ("nebula.engine",)
    assert report.affected_modules == ("nebula.route", "test_route")
    assert [item.path for item in report.tests] == ["tests/test_route.py"]
    assert report.tests[0].severity == "medium"
    assert report.tests[0].dependency_chain == (
        "nebula.engine",
        "nebula.route",
        "test_route",
    )


def test_reports_non_python_changes_as_unmatched(project: Path) -> None:
    graph = scan_repository(project, load_config(project))
    report = analyze_impact(graph, ["README.md"])
    assert report.unmatched_files == ("README.md",)
    assert report.tests == ()


def test_changed_test_is_reported_directly(project: Path) -> None:
    graph = scan_repository(project, load_config(project))
    report = analyze_impact(graph, ["tests/test_route.py"])
    assert report.tests[0].distance == 0
    assert report.tests[0].severity == "high"

