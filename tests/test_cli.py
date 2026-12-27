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
