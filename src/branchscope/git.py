from __future__ import annotations

import subprocess
from pathlib import Path


class GitError(RuntimeError):
    """Raised when a Git query cannot be completed."""


def _run_git(root: Path, *arguments: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    try:
        result = subprocess.run(
            ["git", *arguments],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except FileNotFoundError as exc:
        raise GitError("Git was not found on PATH") from exc
    if check and result.returncode:
        message = result.stderr.strip() or "Git command failed"
        raise GitError(message)
    return result


def changed_files(root: Path, base: str | None = None) -> list[str]:
    root = root.resolve()
    repository = _run_git(root, "rev-parse", "--show-toplevel", check=False)
    if repository.returncode:
        raise GitError("this directory is not inside a Git repository")
    git_root = Path(repository.stdout.strip()).resolve()
    try:
        prefix = root.relative_to(git_root).as_posix()
    except ValueError as exc:
        raise GitError("project directory is outside its Git repository") from exc
    if prefix == ".":
        prefix = ""

    path_sets: list[str] = []
    if base:
        comparison = _run_git(
            git_root,
            "diff",
            "--name-only",
            "--diff-filter=ACMRD",
            "-z",
            f"{base}...HEAD",
            check=False,
        )
        if comparison.returncode:
            message = comparison.stderr.strip() or f"could not compare with base '{base}'"
            raise GitError(message)
        path_sets.append(comparison.stdout)

    for arguments in (
        ("diff", "--name-only", "--diff-filter=ACMRD", "-z"),
        ("diff", "--cached", "--name-only", "--diff-filter=ACMRD", "-z"),
        ("ls-files", "--others", "--exclude-standard", "-z"),
    ):
        result = _run_git(git_root, *arguments, check=False)
        if result.returncode:
            raise GitError(result.stderr.strip() or "could not read changed files from Git")
        path_sets.append(result.stdout)

    paths: set[str] = set()
    for output in path_sets:
        for raw_path in output.split("\0"):
            if not raw_path:
                continue
            normalized = raw_path.replace("\\", "/")
            if prefix:
                prefix_with_slash = prefix.rstrip("/") + "/"
                if not normalized.startswith(prefix_with_slash):
                    continue
                normalized = normalized[len(prefix_with_slash) :]
            paths.add(normalized)
    return sorted(paths)
