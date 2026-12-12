import sys
from datetime import timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from inkling.cli import main
from inkling.capsule import _now


def test_cli_new_list_open_delete(tmp_path, capsys):
    future = (_now() + timedelta(days=30)).strftime("%Y-%m-%d")
    rc = main(["--home", str(tmp_path), "new", "t", future, "--letter", "hello"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "sealed capsule" in out

    rc = main(["--home", str(tmp_path), "list"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "sealed" in out

    # find the id from the file
    files = list((tmp_path / "capsules").glob("*.json"))
    assert len(files) == 1
    cid = files[0].stem

    rc = main(["--home", str(tmp_path), "open", cid])
    assert rc == 2  # sealed

    rc = main(["--home", str(tmp_path), "delete", cid])
    assert rc == 0
    assert list((tmp_path / "capsules").glob("*.json")) == []


def test_cli_open_after_unlock(tmp_path, capsys):
    past = (_now() - timedelta(days=1)).strftime("%Y-%m-%d")
    rc = main(["--home", str(tmp_path), "new", "t", past, "--letter", "hello"])
    assert rc == 0
    files = list((tmp_path / "capsules").glob("*.json"))
    cid = files[0].stem
    rc = main(["--home", str(tmp_path), "open", cid])
    assert rc == 0
    assert "hello" in capsys.readouterr().out
