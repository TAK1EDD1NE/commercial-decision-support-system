"""Tests for the Oracle extraction layer (live DB mocked)."""

import pandas as pd

from ml_pipeline.config import CSV_FILES
from ml_pipeline.extraction import TABLE_SPECS, extract_table, run_extraction


class FakeConn:
    """Returns canned rows per table (matched by the table's own SQL)."""

    def __init__(self, rows_by_name: dict):
        self.lookup = {
            spec["sql"]: rows_by_name.get(name, {"cols": ["X"], "rows": []})
            for name, spec in TABLE_SPECS.items()
        }
        self.executed = []

    def cursor(self):
        return FakeCursor(self)


class FakeCursor:
    def __init__(self, conn: FakeConn):
        self.conn = conn

    def execute(self, sql, params=None):
        self.conn.executed.append((sql, params))
        self._result = self.conn.lookup.get(sql, {"cols": ["X"], "rows": []})
        self.description = [(c, None, None, None, None, None, None) for c in self._result["cols"]]
        return self

    def fetchall(self):
        return self._result["rows"]


def test_table_specs_cover_config():
    assert set(CSV_FILES) == set(TABLE_SPECS)


def test_incremental_specs_cut_off_at_month_start():
    """Incremental pulls must only ingest completed months: rows strictly before
    the 1st of the current month, never the partial current month."""
    for name, spec in TABLE_SPECS.items():
        if not spec["incremental"]:
            continue
        assert "TRUNC(SYSDATE, 'MM')" in spec["sql"], name
        assert "TRUNC(SYSDATE) + 1" not in spec["sql"], name


def test_incremental_specs_bind_watermark_reference_do_not():
    for name, spec in TABLE_SPECS.items():
        has_wm = ":watermark" in spec["sql"]
        assert has_wm == spec["incremental"], name


def test_extract_table_binds_watermark():
    conn = FakeConn({"factures": {"cols": ["FACTURE_ID"], "rows": [(1,)]}})
    df = extract_table(conn, TABLE_SPECS["factures"]["sql"], pd.Timestamp("2026-06-01"))
    assert df["FACTURE_ID"].tolist() == [1]
    params = conn.executed[0][1]
    assert params["watermark"] == pd.Timestamp("2026-06-01").to_pydatetime()


def test_run_extraction_incremental_dedupes(tmp_path):
    existing = pd.DataFrame({
        "FACTURE_ID": [1, 2],
        "DATE_FACTURE": ["2026-05-01 00:00:00.000", "2026-05-02 00:00:00.000"],
        "MONTANT": [100.0, 200.0],
    })
    existing.to_csv(tmp_path / "factures.csv", sep=";", index=False)
    conn = FakeConn({"factures": {
        "cols": ["FACTURE_ID", "DATE_FACTURE", "MONTANT"],
        "rows": [
            (2, pd.Timestamp("2026-05-02"), 999.0),
            (3, pd.Timestamp("2026-05-03"), 300.0),
        ],
    }})
    counts = run_extraction(data_dir=tmp_path, conn=conn)
    assert counts["factures"] == 2
    out = pd.read_csv(tmp_path / "factures.csv", sep=";")
    assert len(out) == 3
    assert out.loc[out["FACTURE_ID"] == 2, "MONTANT"].iloc[0] == 999.0


def test_run_extraction_full_replaces(tmp_path):
    pd.DataFrame({"FACTURE_ID": [1], "MONTANT": [100.0]}).to_csv(
        tmp_path / "factures.csv", sep=";", index=False)
    conn = FakeConn({"factures": {
        "cols": ["FACTURE_ID", "MONTANT"],
        "rows": [(9, 999.0)],
    }})
    run_extraction(full=True, data_dir=tmp_path, conn=conn)
    out = pd.read_csv(tmp_path / "factures.csv", sep=";")
    assert list(out["FACTURE_ID"]) == [9]


def test_run_extraction_creates_all_files(tmp_path):
    run_extraction(data_dir=tmp_path, conn=FakeConn({}))
    for filename in CSV_FILES.values():
        assert (tmp_path / filename).exists()


def test_join_table_uses_parent_watermark(tmp_path):
    pd.DataFrame({"RIST_PERIODE_PK": [1], "DATE_CACULE": ["2026-06-30 00:00:00.000"]}).to_csv(
        tmp_path / "ristournes.csv", sep=";", index=False)
    conn = FakeConn({})
    run_extraction(data_dir=tmp_path, conn=conn)
    calc_sql = TABLE_SPECS["ristournes_client_calc"]["sql"]
    params = [p for s, p in conn.executed if s == calc_sql][0]
    assert params["watermark"] == pd.Timestamp("2026-06-30").to_pydatetime()
