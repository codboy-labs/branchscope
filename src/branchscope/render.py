from __future__ import annotations

import html
import json
from dataclasses import asdict

from .models import ImpactReport, RepoGraph


def graph_data(graph: RepoGraph) -> dict[str, object]:
    nodes = [
        {
            "name": node.name,
            "path": node.path,
            "dependencies": list(node.dependencies),
            "is_test": node.is_test,
            "syntax_error": node.syntax_error,
        }
        for node in sorted(graph.nodes.values(), key=lambda item: item.name)
    ]
    edges = [
        {"source": node.name, "target": dependency}
        for node in sorted(graph.nodes.values(), key=lambda item: item.name)
        for dependency in node.dependencies
    ]
    return {
        "root": str(graph.root),
        "node_count": len(nodes),
        "edge_count": len(edges),
        "nodes": nodes,
        "edges": edges,
        "diagnostics": [asdict(item) for item in graph.diagnostics],
    }


def impact_data(report: ImpactReport) -> dict[str, object]:
    return {
        "changed_files": list(report.changed_files),
        "changed_modules": list(report.changed_modules),
        "unmatched_files": list(report.unmatched_files),
        "affected_modules": list(report.affected_modules),
        "tests": [asdict(item) for item in report.tests],
        "diagnostics": [asdict(item) for item in report.diagnostics],
    }


def render_json(data: dict[str, object]) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True)


def render_graph_text(graph: RepoGraph) -> str:
    lines = [
        f"BranchScope graph: {len(graph.nodes)} modules, "
        f"{sum(len(node.dependencies) for node in graph.nodes.values())} imports",
        "",
    ]
    for node in sorted(graph.nodes.values(), key=lambda item: item.name):
        marker = " [test]" if node.is_test else ""
        lines.append(f"{node.name}{marker}  ({node.path})")
        for dependency in node.dependencies:
            lines.append(f"  -> {dependency}")
    if graph.diagnostics:
        lines.extend(("", f"Diagnostics: {len(graph.diagnostics)}"))
        lines.extend(f"  {item.path}: {item.message}" for item in graph.diagnostics)
    return "\n".join(lines)


def render_mermaid(graph: RepoGraph) -> str:
    names = sorted(graph.nodes)
    identifiers = {name: f"m{index}" for index, name in enumerate(names)}
    lines = ["flowchart LR"]
    for name in names:
        node = graph.nodes[name]
        label = f"{html.escape(name)}<br/>{html.escape(node.path)}"
        lines.append(f'  {identifiers[name]}["{label}"]')
    for name in names:
        for dependency in graph.nodes[name].dependencies:
            lines.append(f"  {identifiers[name]} --> {identifiers[dependency]}")
    return "\n".join(lines)


def render_impact_text(report: ImpactReport) -> str:
    lines = [
        f"Changed files: {len(report.changed_files)}",
        f"Python modules: {len(report.changed_modules)}",
        f"Affected modules: {len(report.affected_modules)}",
        f"Impacted tests: {len(report.tests)}",
    ]
    if report.changed_files:
        lines.extend(("", "Changes:"))
        lines.extend(f"  {path}" for path in report.changed_files)
    if report.tests:
        lines.extend(("", "Recommended tests:"))
        for item in report.tests:
            lines.append(
                f"  [{item.severity}] {item.path} "
                f"(distance {item.distance}; via {' → '.join(item.dependency_chain)})"
            )
    else:
        lines.extend(("", "No impacted tests were found."))
    if report.unmatched_files:
        lines.extend(("", "Changes outside the Python import graph:"))
        lines.extend(f"  {path}" for path in report.unmatched_files)
    if report.diagnostics:
        lines.extend(("", "Diagnostics:"))
        lines.extend(f"  {item.path}: {item.message}" for item in report.diagnostics)
    return "\n".join(lines)


def render_impact_github_actions(report: ImpactReport) -> str:
    """Render outputs that workflows can append directly to GITHUB_OUTPUT."""
    paths = [item.path for item in report.tests]
    return "\n".join(
        (
            f"test_paths={json.dumps(paths, ensure_ascii=False)}",
            f"run_all={'true' if not paths else 'false'}",
        )
    )


def render_impact_markdown(report: ImpactReport) -> str:
    lines = [
        "# BranchScope impact report",
        "",
        f"- Changed files: {len(report.changed_files)}",
        f"- Changed Python modules: {len(report.changed_modules)}",
        f"- Affected modules: {len(report.affected_modules)}",
        f"- Recommended tests: {len(report.tests)}",
        "",
        "## Recommended tests",
        "",
    ]
    if report.tests:
        lines.extend(
            f"- **{item.severity}** — {item.path} "
            f"(distance {item.distance}; via {' → '.join(item.dependency_chain)})"
            for item in report.tests
        )
    else:
        lines.append("No impacted tests were found.")
    if report.unmatched_files:
        lines.extend(("", "## Changes outside the Python import graph", ""))
        lines.extend(f"- {path}" for path in report.unmatched_files)
    return "\n".join(lines)


def _document(title: str, body: str) -> str:
    safe_title = html.escape(title)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{safe_title}</title>
  <style>
    :root {{ color-scheme: light dark; font-family: system-ui, sans-serif; }}
    body {{ max-width: 980px; margin: 2rem auto; padding: 0 1rem; line-height: 1.55; }}
    h1, h2 {{ line-height: 1.2; }}
    code, pre {{ font-family: ui-monospace, SFMono-Regular, Consolas, monospace; }}
    code {{ overflow-wrap: anywhere; }}
    pre {{ overflow-x: auto; padding: 1rem; background: color-mix(in srgb, CanvasText 8%, Canvas); border-radius: .6rem; }}
    table {{ width: 100%; border-collapse: collapse; }}
    th, td {{ text-align: left; vertical-align: top; padding: .55rem; border-bottom: 1px solid color-mix(in srgb, CanvasText 18%, Canvas); }}
    .muted {{ opacity: .72; }}
    .high {{ font-weight: 700; }}
    .medium {{ font-weight: 600; }}
    @media (max-width: 540px) {{ body {{ margin: 1rem auto; }} }}
  </style>
</head>
<body>
{body}
</body>
</html>
"""


def render_graph_html(graph: RepoGraph) -> str:
    rows: list[str] = []
    for node in sorted(graph.nodes.values(), key=lambda item: item.name):
        dependencies = ", ".join(node.dependencies) or "No internal imports"
        kind = "test" if node.is_test else "module"
        rows.append(
            "<tr>"
            f"<td><code>{html.escape(node.name)}</code></td>"
            f"<td>{html.escape(node.path)}</td>"
            f"<td>{kind}</td>"
            f"<td>{html.escape(dependencies)}</td>"
            "</tr>"
        )
    diagnostics = "".join(
        f"<li><code>{html.escape(item.path)}</code>: {html.escape(item.message)}</li>"
        for item in graph.diagnostics
    )
    body = (
        "<h1>BranchScope import graph</h1>"
        f"<p class=\"muted\">{len(graph.nodes)} modules · "
        f"{sum(len(node.dependencies) for node in graph.nodes.values())} internal imports</p>"
        "<table><thead><tr><th>Module</th><th>File</th><th>Type</th><th>Imports</th>"
        "</tr></thead><tbody>"
        + "".join(rows)
        + "</tbody></table>"
        + (f"<h2>Diagnostics</h2><ul>{diagnostics}</ul>" if diagnostics else "")
    )
    return _document("BranchScope import graph", body)


def render_impact_html(report: ImpactReport) -> str:
    rows = "".join(
        "<tr>"
        f"<td class=\"{item.severity}\">{html.escape(item.severity)}</td>"
        f"<td><code>{html.escape(item.path)}</code></td>"
        f"<td>{item.distance}</td>"
        f"<td>{html.escape(' → '.join(item.dependency_chain))}</td>"
        "</tr>"
        for item in report.tests
    )
    if not rows:
        rows = '<tr><td colspan="4">No impacted tests were found.</td></tr>'
    changed = "".join(f"<li><code>{html.escape(path)}</code></li>" for path in report.changed_files)
    unmatched = "".join(
        f"<li><code>{html.escape(path)}</code></li>" for path in report.unmatched_files
    )
    body = (
        "<h1>BranchScope impact report</h1>"
        f"<p class=\"muted\">{len(report.changed_files)} changed files · "
        f"{len(report.affected_modules)} affected modules · {len(report.tests)} recommended tests</p>"
        "<h2>Recommended tests</h2>"
        "<table><thead><tr><th>Risk</th><th>Test file</th><th>Distance</th><th>Import chain</th>"
        "</tr></thead><tbody>"
        + rows
        + "</tbody></table>"
        + (f"<h2>Changed files</h2><ul>{changed}</ul>" if changed else "")
        + (
            f"<h2>Outside the Python import graph</h2><ul>{unmatched}</ul>"
            if unmatched
            else ""
        )
    )
    return _document("BranchScope impact report", body)

