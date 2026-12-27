import subprocess
import sys

import pytest

from linocut.cli import main


def test_version(capsys):
    with pytest.raises(SystemExit) as e:
        main(["--version"])
    assert e.value.code == 0
    assert capsys.readouterr().out.startswith("linocut 0.")


def test_no_arguments_shows_the_help(capsys):
    assert main([]) == 0
    assert "usage: linocut" in capsys.readouterr().out


def test_usage_error_is_one_line(capsys):
    with pytest.raises(SystemExit) as e:
        main(["--nope"])
    assert e.value.code == 2
    assert capsys.readouterr().err.count("\n") == 1


@pytest.mark.parametrize("command", ["init", "redraw", "trace", "paths", "minify", "compare"])
def test_every_command_has_help(cli, command):
    code, out, _ = cli(command, "--help")
    assert code == 0
    assert out.startswith(f"usage: linocut {command}")


def test_closed_pipe_is_not_an_error(tmp_path):
    svg = tmp_path / "many.svg"
    svg.write_text("<svg>" + '<path d="M0 0z"/>' * 20000 + "</svg>")
    command = [sys.executable, "-c", "from linocut.cli import run; run()", "paths", str(svg)]
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
        process.stdout.readline()
        process.stdout.close()
        assert process.stderr.read() == b""
