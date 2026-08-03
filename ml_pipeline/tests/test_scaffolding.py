"""Guards for the extraction scaffolding (config + dependencies)."""

from pathlib import Path

import pandas as pd

from ml_pipeline.config import EXTRACT_START_DATE

REPO = Path(__file__).resolve().parents[1]


def test_extract_start_date_parses():
    assert pd.Timestamp(EXTRACT_START_DATE) == pd.Timestamp("2016-01-01")


def test_requirements_include_db_deps():
    req = (REPO / "requirements.txt").read_text(encoding="utf-8")
    assert "python-oracledb" in req
    assert "python-dotenv" in req


def test_env_example_documents_all_vars():
    example = (REPO / ".env.example").read_text(encoding="utf-8")
    for var in ("ORACLE_HOST", "ORACLE_PORT", "ORACLE_SERVICE",
                "ORACLE_USER", "ORACLE_PASSWORD", "CRON_SCHEDULE"):
        assert var in example
