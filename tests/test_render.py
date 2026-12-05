from pathlib import Path

from branchscope.analysis import analyze_impact
from branchscope.config import load_config
from branchscope.render import (
    graph_data,
    impact_data,
    render_graph_html,
    render_impact_html,
    render_json,
    render_mermaid,
)
from branchscope.scanner import scan_repository


def test_json_contains_graph_edges(project: Path) -> None:
    graph = scan_repository(project, load_config(project))
    rendered = render_json(graph_data(graph))
    assert '"source": "nebula.route"' in rendered
    assert '"target": "nebula.engine"' in rendered


def test_mermaid_has_stable_node_ids(project: Path) -> None:
    graph = scan_repository(project, load_config(project))
    rendered = render_mermaid(graph)
    assert rendered.startswith("flowchart LR")
    assert "-->" in rendered


def test_html_escapes_module_names(project: Path) -> None:
    graph = scan_repository(project, load_config(project))
    graph.nodes["nebula.route"].path = "<script>alert(1)</script>.py"
    rendered = render_graph_html(graph)
    assert "&lt;script&gt;" in rendered
    assert "<script>alert(1)</script>" not in rendered


def test_impact_html_and_json_render_tests(project: Path) -> None:
    graph = scan_repository(project, load_config(project))
    report = analyze_impact(graph, ["src/nebula/engine.py"])
    html_report = render_impact_html(report)
    json_report = render_json(impact_data(report))
    assert "tests/test_route.py" in html_report
    assert "nebula.engine → nebula.route → test_route" in html_report
    assert '"severity": "medium"' in json_report
    assert '"dependency_chain": [' in json_report

