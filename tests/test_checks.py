"""
tests/test_checks.py
Unit + integration tests for the Soda DQ POC.
Run with: pytest tests/ -v
"""

import json
import os
import sqlite3
import sys
from pathlib import Path

import pandas as pd
import pytest

# Make project root importable
sys.path.insert(0, str(Path(__file__).parent.parent))
from run_checks import load_csv_to_sqlite, build_report_dict, run_soda_scan

CSV_PATH    = "data/customer_orders.csv"
DB_PATH     = "/tmp/soda_poc_test.db"
CHECKS_PATH = "checks/checks.yml"
TABLE       = "customer_orders"


# ── Fixtures ─────────────────────────────────────────────────────
@pytest.fixture(scope="session", autouse=True)
def ensure_csv():
    """Generate CSV if it doesn't exist yet."""
    if not Path(CSV_PATH).exists():
        import subprocess
        subprocess.run([sys.executable, "scripts/generate_data.py"], check=True)


@pytest.fixture(scope="session")
def loaded_db(ensure_csv):
    load_csv_to_sqlite(CSV_PATH, DB_PATH, TABLE)
    yield DB_PATH


# ── Data generation tests ────────────────────────────────────────
class TestDataGeneration:
    def test_csv_exists(self, ensure_csv):
        assert Path(CSV_PATH).exists(), "CSV file must exist"

    def test_csv_not_empty(self, ensure_csv):
        df = pd.read_csv(CSV_PATH)
        assert len(df) > 100, "CSV must have more than 100 rows"

    def test_expected_columns(self, ensure_csv):
        df = pd.read_csv(CSV_PATH)
        expected = {"order_id", "customer_id", "product", "quantity",
                    "unit_price", "order_status", "order_date", "region",
                    "email", "discount_pct"}
        assert expected.issubset(set(df.columns))

    def test_has_nulls(self, ensure_csv):
        """Confirm intentional nulls are present."""
        df = pd.read_csv(CSV_PATH)
        assert df.isnull().any().any(), "Dataset should contain nulls"

    def test_has_duplicates(self, ensure_csv):
        df = pd.read_csv(CSV_PATH)
        assert df.duplicated().any(), "Dataset should contain duplicate rows"


# ── SQLite loader tests ──────────────────────────────────────────
class TestSQLiteLoader:
    def test_db_created(self, loaded_db):
        assert Path(loaded_db).exists()

    def test_table_exists(self, loaded_db):
        conn = sqlite3.connect(loaded_db)
        cur  = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [r[0] for r in cur.fetchall()]
        conn.close()
        assert TABLE in tables

    def test_row_count_matches(self, loaded_db):
        df   = pd.read_csv(CSV_PATH)
        conn = sqlite3.connect(loaded_db)
        (cnt,) = conn.execute(f"SELECT COUNT(*) FROM {TABLE}").fetchone()
        conn.close()
        assert cnt == len(df)


# ── Soda scan smoke test ─────────────────────────────────────────
class TestSodaScan:
    def test_scan_executes(self, loaded_db):
        scan = run_soda_scan(CHECKS_PATH, loaded_db, TABLE)
        assert scan is not None

    def test_checks_are_returned(self, loaded_db):
        scan   = run_soda_scan(CHECKS_PATH, loaded_db, TABLE)
        checks = scan.get_checks()
        assert len(checks) > 0, "Scan must return at least one check result"

    def test_report_dict_structure(self, loaded_db):
        scan   = run_soda_scan(CHECKS_PATH, loaded_db, TABLE)
        report = build_report_dict(scan)
        for key in ("scan_definition", "generated_at", "total_checks",
                    "passed", "failed", "warned", "checks"):
            assert key in report

    def test_some_checks_pass(self, loaded_db):
        """At minimum the row_count check should pass."""
        scan   = run_soda_scan(CHECKS_PATH, loaded_db, TABLE)
        report = build_report_dict(scan)
        assert report["passed"] > 0
