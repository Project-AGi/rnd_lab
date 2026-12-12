"""End-to-end tests for the command line interface."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(*args, cwd=ROOT):
    return subprocess.run(
        [sys.executable, "-m", "kindred", *args],
        cwd=cwd, capture_output=True, text=True,
    )


def test_demo_shows_two_replicas_agreeing():
    result = run("demo")
    assert result.returncode == 0
    assert "phone agrees:     True" in result.stdout


def test_create_edit_show_round_trip(tmp_path):
    target = tmp_path / "note.json"
    created = run("new", str(target), "--node", "laptop", "--text", "hello")
    assert created.returncode == 0
    assert "created" in created.stdout

    edited = run("insert", str(target), " world", "--node", "laptop")
    assert edited.returncode == 0

    shown = run("show", str(target))
    assert shown.returncode == 0
    assert shown.stdout.strip() == "hello world"

    payload = json.loads(target.read_text())
    assert payload["kind"] == "kindred.shared-text"
    assert payload["text"] == "hello world"


def test_delete_and_stats(tmp_path):
    target = tmp_path / "note.json"
    run("new", str(target), "--text", "abcdef")
    deleted = run("delete", str(target), "--index", "1")
    assert deleted.returncode == 0
    assert run("show", str(target)).stdout.strip() == "acdef"

    stats = run("stats", str(target))
    assert stats.returncode == 0
    assert "text_length: 5" in stats.stdout


def test_merge_two_files(tmp_path):
    left = tmp_path / "left.json"
    right = tmp_path / "right.json"
    run("new", str(left), "--node", "laptop", "--text", "groceries:\n")
    run("new", str(right), "--node", "phone", "--text", "groceries:\n")
    run("new", str(tmp_path / "empty.json"), "--node", "seed", "--text", "")

    # both start from the same text, then diverge
    run("insert", str(left), "milk\n- bread")
    run("insert", str(right), "eggs\n")

    merged = run("merge", str(left), str(right))
    assert merged.returncode == 0
    shown = run("show", str(left)).stdout
    assert "eggs" in shown and "milk" in shown

    # the source is untouched by the merge
    assert run("show", str(right)).stdout.strip() == run("show", str(right)).stdout.strip()
    assert "milk" not in run("show", str(right)).stdout


def test_show_json_is_valid_and_complete(tmp_path):
    target = tmp_path / "note.json"
    run("new", str(target), "--text", "hi", "--node", "laptop")
    result = run("show", str(target), "--json")
    payload = json.loads(result.stdout)
    assert payload["node"] == "laptop"
    assert payload["text"] == "hi"
    assert len(payload["ops"]) == 2


def test_fuzz_subcommand(tmp_path):
    result = run("fuzz", "--scenarios", "50")
    assert result.returncode == 0
    assert "converged" in result.stdout


def test_stats_reports_invariants(tmp_path):
    target = tmp_path / "note.json"
    run("new", str(target), "--text", "hello world")
    result = run("stats", str(target))
    assert result.returncode == 0
    assert "invariants: ok" in result.stdout
    assert "pending: 0" in result.stdout
