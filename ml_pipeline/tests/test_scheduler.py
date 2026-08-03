"""Tests for the scheduler guard logic and the monthly job CLI."""

import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))       # ml_pipeline/
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import monthly_job
from ml_pipeline.scheduler import is_job_due, parse_marker


def test_is_job_due_without_marker():
    assert is_job_due(None, datetime(2026, 8, 1)) is True


def test_is_job_due_same_month_skips():
    assert is_job_due(datetime(2026, 8, 1), datetime(2026, 8, 10)) is False


def test_is_job_due_new_month_runs():
    assert is_job_due(datetime(2026, 7, 1), datetime(2026, 8, 1)) is True


def test_is_job_due_short_month_boundary():
    # Feb run -> Mar 1 is only 28 days later, still a fresh month
    assert is_job_due(datetime(2026, 2, 1), datetime(2026, 3, 1)) is True


def test_is_job_due_stale_retries():
    # marker 30 days old and last month -> overdue
    assert is_job_due(datetime(2026, 7, 2), datetime(2026, 8, 1)) is True


def test_parse_marker_missing(tmp_path):
    assert parse_marker(tmp_path / "missing") is None


def test_parse_marker_roundtrip(tmp_path):
    p = tmp_path / ".last_extract"
    p.write_text("2026-08-01T02:30:00")
    assert parse_marker(p) == datetime(2026, 8, 1, 2, 30)


class _FakeResult:
    def __init__(self, returncode):
        self.returncode = returncode


def test_monthly_job_force_writes_marker(monkeypatch, tmp_path):
    monkeypatch.setattr(monthly_job, "OUTPUTS_DIR", tmp_path)
    monkeypatch.setattr(monthly_job.subprocess, "run",
                        lambda cmd: _FakeResult(0))
    rc = monthly_job.main(["--force"])
    assert rc == 0
    assert (tmp_path / ".last_extract").exists()


def test_monthly_job_failure_skips_marker(monkeypatch, tmp_path):
    monkeypatch.setattr(monthly_job, "OUTPUTS_DIR", tmp_path)
    monkeypatch.setattr(monthly_job.subprocess, "run",
                        lambda cmd: _FakeResult(1))
    rc = monthly_job.main(["--force"])
    assert rc == 1
    assert not (tmp_path / ".last_extract").exists()


def test_monthly_job_not_due_skips(monkeypatch, tmp_path):
    monkeypatch.setattr(monthly_job, "OUTPUTS_DIR", tmp_path)
    marker = tmp_path / ".last_extract"
    marker.write_text("2026-08-01T02:30:00")
    monkeypatch.setattr(monthly_job, "parse_marker", lambda _path: datetime(2026, 8, 1))
    monkeypatch.setattr(monthly_job, "_now", lambda: datetime(2026, 8, 10))
    monkeypatch.setattr(monthly_job.subprocess, "run",
                        lambda cmd: (_ for _ in ()).throw(AssertionError("should not run")))
    rc = monthly_job.main([])
    assert rc == 0