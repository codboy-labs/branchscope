from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .analysis import analyze_impact
from .config import CONFIG_NAME, ConfigError, load_config
from .git import GitError, changed_files
from .render import (
    graph_data,
    impact_data,
    render_graph_html,
    render_graph_text,
    render_impact_github_actions,
    render_impact_html,
    render_impact_markdown,
    render_impact_text,
    render_json,
    render_mermaid,
)
from .scanner import scan_repository

DEFAULT_CONFIG = """[branchscope]
source_roots = []
test_paths = ["tests", "test"]
exclude = [".git", ".venv", "venv", "__pycache__", "build", "dist", "node_modules"]
"""


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="branchscope",
        description="Find Python tests likely to be affected by your changes.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    graph = commands.add_parser("graph", help="scan imports and render the module graph")
    graph.add_argument("path", nargs="?", default=".", help="repository or source directory")
    graph.add_argument(
        "--format",
        choices=("text", "json", "mermaid", "html"),
        default="text",
        help="report format",
    )
    graph.add_argument("--output", help="write the report to a file instead of stdout")

    impact = commands.add_parser("impact", help="recommend tests for changed files")
    impact.add_argument("path", nargs="?", default=".", help="repository root")
    impact.add_argument("--base", help="compare the branch with BASE...HEAD before checking local edits")
    impact.add_argument(
        "--changed",
        action="append",
        help="analyze this changed file; may be supplied more than once",
    )
    impact.add_argument(
        "--format",
        choices=("text", "json", "markdown", "html", "github-actions"),
        default="text",
        help="report format",
    )
    impact.add_argument("--output", help="write the report to a file instead of stdout")

    init = commands.add_parser("init", help="write a starter .branchscope.toml")
    init.add_argument("path", nargs="?", default=".", help="repository root")
    init.add_argument("--force", action="store_true", help="replace an existing config file")
    return parser


def _write_or_print(content: str, output: str | None, root: Path) -> None:
    if output:
        destination = Path(output)
        if not destination.is_absolute():
            destination = root / destination
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content + "\n", encoding="utf-8")
        print(f"Wrote report to {destination}")
    else:
        print(content)


def _run_graph(args: argparse.Namespace) -> int:
    root = Path(args.path).resolve()
    config = load_config(root)
    graph = scan_repository(root, config)
    renderers = {
        "text": lambda: render_graph_text(graph),
        "json": lambda: render_json(graph_data(graph)),
        "mermaid": lambda: render_mermaid(graph),
        "html": lambda: render_graph_html(graph),
    }
    _write_or_print(renderers[args.format](), args.output, root)
    return 0


def _run_impact(args: argparse.Namespace) -> int:
    root = Path(args.path).resolve()
    config = load_config(root)
    graph = scan_repository(root, config)
    files = args.changed if args.changed else changed_files(root, args.base)
    report = analyze_impact(graph, files)
    renderers = {
        "text": lambda: render_impact_text(report),
        "json": lambda: render_json(impact_data(report)),
        "markdown": lambda: render_impact_markdown(report),
        "html": lambda: render_impact_html(report),
        "github-actions": lambda: render_impact_github_actions(report),
    }
    _write_or_print(renderers[args.format](), args.output, root)
    return 0


def _run_init(args: argparse.Namespace) -> int:
    root = Path(args.path).resolve()
    if not root.is_dir():
        raise ValueError(f"not a directory: {root}")
    destination = root / CONFIG_NAME
    if destination.exists() and not args.force:
        raise FileExistsError(f"{destination} already exists; use --force to replace it")
    destination.write_text(DEFAULT_CONFIG, encoding="utf-8")
    print(f"Created {destination}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "graph":
            return _run_graph(args)
        if args.command == "impact":
            return _run_impact(args)
        if args.command == "init":
            return _run_init(args)
    except (ConfigError, GitError, OSError, ValueError) as exc:
        print(f"branchscope: error: {exc}", file=sys.stderr)
        return 2
    return 0

