"""Tests for the extraction CLI and the run.py entrypoint."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))       # ml_pipeline/
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import extract_oracle
import run


def test_cli_dry_run_flag(monkeypatch, tmp_path):
    calls = {}

    def fake(full=False, data_dir=None, dry_run=False):
        calls["full"] = full
        calls["dry_run"] = dry_run
        calls["data_dir"] = data_dir

    monkeypatch.setattr(extract_oracle, "run_extraction", fake)
    extract_oracle.main(["--dry-run", "--data-dir", str(tmp_path)])
    assert calls["dry_run"] is True
    assert calls["full"] is False
    assert calls["data_dir"] == str(tmp_path)


def test_cli_full_flag(monkeypatch, tmp_path):
    calls = {}
    monkeypatch.setattr(extract_oracle, "run_extraction",
                        lambda **kw: calls.update(kw))
    extract_oracle.main(["--full"])
    assert calls["full"] is True


def test_run_py_extract_flag(monkeypatch, tmp_path):
    calls = {}

    def fake_extract(full=False, data_dir=None, dry_run=False):
        calls["full"] = full
        calls["data_dir"] = data_dir

    def fake_pipeline(data_dir=None):
        calls["pipeline"] = data_dir
        return {"status": "success"}

    monkeypatch.setattr(run, "run_extraction", fake_extract)
    monkeypatch.setattr(run, "run_full_pipeline", fake_pipeline)
    rc = run.main(["--extract", "--data-dir", str(tmp_path)])
    assert rc == 0
    assert calls["full"] is False
    assert calls["pipeline"] == tmp_path


def test_run_py_plain_still_pipelines(monkeypatch):
    calls = {}
    monkeypatch.setattr(run, "run_extraction", lambda **kw: calls.setdefault("extract", True))
    monkeypatch.setattr(run, "run_full_pipeline", lambda data_dir=None: {"status": "success"})
    rc = run.main([])
    assert rc == 0
    assert "extract" not in calls  # no extraction without --extract