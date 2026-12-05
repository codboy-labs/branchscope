from pathlib import Path

from branchscope.cli import main


def test_init_writes_config(tmp_path: Path, capsys) -> None:
    assert main(["init", str(tmp_path)]) == 0
    assert (tmp_path / ".branchscope.toml").exists()
    assert "Created" in capsys.readouterr().out


def test_graph_json_command(project: Path, capsys) -> None:
    assert main(["graph", str(project), "--format", "json"]) == 0
    output = capsys.readouterr().out
    assert '"node_count"' in output
    assert '"nebula.route"' in output


def test_impact_github_actions_outputs_selected_tests(project: Path, capsys) -> None:
    assert main(
        ["impact", str(project), "--changed", "src/nebula/engine.py", "--format", "github-actions"]
    ) == 0
    output = capsys.readouterr().out
    assert 'test_paths=["tests/test_route.py"]' in output
    assert "run_all=false" in output


def test_impact_github_actions_falls_back_to_full_suite(project: Path, capsys) -> None:
    assert main(
        ["impact", str(project), "--changed", "README.md", "--format", "github-actions"]
    ) == 0
    output = capsys.readouterr().out
    assert "test_paths=[]" in output
    assert "run_all=true" in output

