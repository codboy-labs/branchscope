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
