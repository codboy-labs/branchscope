from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from branchscope.git import GitError, changed_files


def _git(root: Path, *args: str) -> None:
    subprocess.run(
        ["git", *args],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
        env={
            **os.environ,
            "GIT_AUTHOR_NAME": "BranchScope Test",
            "GIT_AUTHOR_EMAIL": "branchscope@example.invalid",
            "GIT_COMMITTER_NAME": "BranchScope Test",
            "GIT_COMMITTER_EMAIL": "branchscope@example.invalid",
        },
    )


def test_detects_staged_unstaged_and_untracked_files(tmp_path: Path) -> None:
    try:
        git_version = subprocess.run(["git", "--version"], capture_output=True)
    except FileNotFoundError:
        pytest.skip("Git is not installed")
    if git_version.returncode:
        pytest.skip("Git is not installed")
    _git(tmp_path, "init", "-b", "main")
    (tmp_path / "tracked.py").write_text("value = 1\n", encoding="utf-8")
    (tmp_path / "staged.py").write_text("value = 1\n", encoding="utf-8")
    _git(tmp_path, "add", "tracked.py")
    _git(tmp_path, "add", "staged.py")
    _git(tmp_path, "commit", "-m", "initial")
    (tmp_path / "tracked.py").write_text("value = 2\n", encoding="utf-8")
    (tmp_path / "staged.py").write_text("value = 2\n", encoding="utf-8")
    _git(tmp_path, "add", "staged.py")
    (tmp_path / "new.py").write_text("value = 3\n", encoding="utf-8")
    assert changed_files(tmp_path) == ["new.py", "staged.py", "tracked.py"]


def test_requires_a_git_repository(tmp_path: Path) -> None:
    with pytest.raises(GitError, match="not inside a Git repository"):
        changed_files(tmp_path)


def test_scopes_changed_paths_to_requested_subdirectory(tmp_path: Path) -> None:
    if subprocess.run(["git", "--version"], capture_output=True).returncode:
        pytest.skip("Git is not installed")
    _git(tmp_path, "init", "-b", "main")
    project = tmp_path / "component"
    project.mkdir()
    (project / "module.py").write_text("value = 1\n", encoding="utf-8")
    _git(tmp_path, "add", "component/module.py")
    _git(tmp_path, "commit", "-m", "initial")
    (project / "module.py").write_text("value = 2\n", encoding="utf-8")
    assert changed_files(project) == ["module.py"]
