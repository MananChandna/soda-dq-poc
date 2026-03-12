"""
run_checks.py
─────────────────────────────────────────────────────────────────
Entry point for the Soda DQ POC.

Steps:
  1. Load CSV into DuckDB as a persistent table.
  2. Run Soda v3 scan against checks/checks.yml.
  3. Print colour-coded summary to console.
  4. Write reports/soda_report.json  (machine-readable).
  5. Write reports/soda_report.html  (human-readable).

Usage:
  python run_checks.py [--data data/customer_orders.csv]
                       [--checks checks/checks.yml]
                       [--reports reports/]
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import duckdb
import pandas as pd
from soda.scan import Scan

# ── ANSI colours ────────────────────────────────────────────────
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
BLUE   = "\033[94m"
RESET  = "\033[0m"
BOLD   = "\033[1m"

# ── Constants ───────────────────────────────────────────────────
TABLE_NAME = "customer_orders"
DB_PATH    = "/tmp/soda_poc.duckdb"


# ────────────────────────────────────────────────────────────────
def parse_outcome(outcome) -> str:
    """
    Normalise outcome to PASS / FAIL / WARN regardless of how
    Soda formats it across versions.
    e.g. <CheckOutcome.PASS: 'pass'>  →  'PASS'
    """
    raw = str(outcome).upper()
    if "PASS" in raw:
        return "PASS"
    if "FAIL" in raw:
        return "FAIL"
    if "WARN" in raw:
        return "WARN"
    return "NONE"


# ────────────────────────────────────────────────────────────────
def load_csv_to_duckdb(csv_path: str, db_path: str, table: str) -> None:
    """Load CSV into DuckDB as a persistent table."""
    print(f"{BLUE}[1/4] Loading CSV → DuckDB ({db_path}) …{RESET}")
    df = pd.read_csv(csv_path)
    print(f"      Rows: {len(df):,}  |  Columns: {list(df.columns)}")

    if Path(db_path).exists():
        Path(db_path).unlink()

    con = duckdb.connect(db_path)
    con.execute(f"CREATE TABLE {table} AS SELECT * FROM df")
    con.close()
    print(f"      ✔  Table '{table}' written to DuckDB.")


# ────────────────────────────────────────────────────────────────
def run_soda_scan(checks_path: str, db_path: str, table: str) -> Scan:
    """Configure and execute a Soda Core v3 scan using DuckDB."""
    print(f"\n{BLUE}[2/4] Running Soda scan …{RESET}")

    scan = Scan()
    scan.set_scan_definition_name("soda-dq-poc")
    scan.set_data_source_name("duckdb_poc")

    scan.add_configuration_yaml_str(f"""
data_source duckdb_poc:
  type: duckdb
  path: {db_path}
""")

    scan.add_sodacl_yaml_file(checks_path)
    scan.execute()
    return scan


# ────────────────────────────────────────────────────────────────
def print_summary(scan: Scan) -> None:
    """Print a colour-coded summary table to stdout."""
    print(f"\n{BLUE}[3/4] Scan results{RESET}")
    print(f"{BOLD}{'─'*70}{RESET}")

    checks = scan._checks or []
    passed = [c for c in checks if parse_outcome(c.outcome) == "PASS"]
    failed = [c for c in checks if parse_outcome(c.outcome) == "FAIL"]
    warned = [c for c in checks if parse_outcome(c.outcome) in ("WARN", "NONE")]

    for check in checks:
        outcome_str = parse_outcome(check.outcome)
        if outcome_str == "PASS":
            colour, symbol = GREEN, "✔"
        elif outcome_str == "FAIL":
            colour, symbol = RED, "✘"
        else:
            colour, symbol = YELLOW, "⚠"
        print(f"  {colour}{symbol} [{outcome_str:4s}]{RESET}  {check.name}")

    print(f"{BOLD}{'─'*70}{RESET}")
    print(
        f"  Total: {len(checks)}  |  "
        f"{GREEN}Passed: {len(passed)}{RESET}  |  "
        f"{RED}Failed: {len(failed)}{RESET}  |  "
        f"{YELLOW}Warned: {len(warned)}{RESET}"
    )
    print(f"{BOLD}{'─'*70}{RESET}\n")


# ────────────────────────────────────────────────────────────────
def build_report_dict(scan: Scan) -> dict:
    """Serialise scan results into a plain dict for JSON export."""
    checks = scan._checks or []
    return {
        "scan_definition": "soda-dq-poc",
        "generated_at":    datetime.utcnow().isoformat() + "Z",
        "total_checks":    len(checks),
        "passed":          sum(1 for c in checks if parse_outcome(c.outcome) == "PASS"),
        "failed":          sum(1 for c in checks if parse_outcome(c.outcome) == "FAIL"),
        "warned":          sum(1 for c in checks if parse_outcome(c.outcome) in ("WARN", "NONE")),
        "checks": [
            {
                "name":       c.name,
                "outcome":    parse_outcome(c.outcome),
                "definition": str(c.check_cfg.source_line) if c.check_cfg else "",
            }
            for c in checks
        ],
        "logs": scan.get_logs_text(),
    }


# ────────────────────────────────────────────────────────────────
def save_reports(report: dict, reports_dir: str) -> None:
    """Write JSON and HTML reports to disk."""
    print(f"{BLUE}[4/4] Saving reports → {reports_dir}{RESET}")
    os.makedirs(reports_dir, exist_ok=True)

    # ── JSON ──────────────────────────────────────────────────────
    json_path = os.path.join(reports_dir, "soda_report.json")
    with open(json_path, "w") as fh:
        json.dump(report, fh, indent=2)
    print(f"      ✔  JSON  → {json_path}")

    # ── HTML ──────────────────────────────────────────────────────
    html_path = os.path.join(reports_dir, "soda_report.html")
    _write_html_report(report, html_path)
    print(f"      ✔  HTML  → {html_path}")


# ────────────────────────────────────────────────────────────────
def _write_html_report(report: dict, path: str) -> None:
    rows_html = ""
    for c in report["checks"]:
        outcome     = c["outcome"].upper()
        badge_color = {
            "PASS": "#22c55e",
            "FAIL": "#ef4444",
            "WARN": "#f59e0b",
            "NONE": "#f59e0b",
        }.get(outcome, "#6b7280")
        rows_html += f"""
        <tr>
          <td>{c['name']}</td>
          <td><span style="background:{badge_color};color:#fff;padding:2px 10px;
               border-radius:12px;font-size:0.82em;font-weight:700;">{outcome}</span></td>
        </tr>"""

    total  = report["total_checks"]
    passed = report["passed"]
    failed = report["failed"]
    warned = report["warned"]
    score  = round((passed / total) * 100, 1) if total else 0

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <title>Soda DQ Report</title>
  <style>
    body  {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
             background:#f8fafc; margin:0; padding:2rem; color:#1e293b; }}
    h1    {{ font-size:1.6rem; margin-bottom:.25rem; }}
    .meta {{ color:#64748b; font-size:.9rem; margin-bottom:2rem; }}
    .kpis {{ display:flex; gap:1rem; margin-bottom:2rem; flex-wrap:wrap; }}
    .kpi  {{ background:#fff; border-radius:12px; padding:1rem 1.5rem;
             box-shadow:0 1px 4px rgba(0,0,0,.08); flex:1; min-width:130px; }}
    .kpi .val {{ font-size:2rem; font-weight:700; }}
    .kpi .lbl {{ font-size:.8rem; color:#64748b; text-transform:uppercase; }}
    table {{ width:100%; border-collapse:collapse; background:#fff;
             border-radius:12px; overflow:hidden;
             box-shadow:0 1px 4px rgba(0,0,0,.08); }}
    th    {{ background:#f1f5f9; text-align:left; padding:.75rem 1rem;
             font-size:.8rem; text-transform:uppercase; color:#475569; }}
    td    {{ padding:.7rem 1rem; border-top:1px solid #f1f5f9; font-size:.9rem; }}
    tr:hover td {{ background:#f8fafc; }}
  </style>
</head>
<body>
  <h1>🧪 Soda Data Quality Report</h1>
  <p class="meta">Generated: {report['generated_at']}  |  Scan: {report['scan_definition']}</p>
  <div class="kpis">
    <div class="kpi"><div class="val">{total}</div><div class="lbl">Total Checks</div></div>
    <div class="kpi"><div class="val" style="color:#22c55e">{passed}</div><div class="lbl">Passed</div></div>
    <div class="kpi"><div class="val" style="color:#ef4444">{failed}</div><div class="lbl">Failed</div></div>
    <div class="kpi"><div class="val" style="color:#f59e0b">{warned}</div><div class="lbl">Warned</div></div>
    <div class="kpi"><div class="val">{score}%</div><div class="lbl">DQ Score</div></div>
  </div>
  <table>
    <thead><tr><th>Check Name</th><th>Outcome</th></tr></thead>
    <tbody>{rows_html}</tbody>
  </table>
</body>
</html>"""
    with open(path, "w") as fh:
        fh.write(html)


# ────────────────────────────────────────────────────────────────
def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Soda DQ POC runner")
    p.add_argument("--data",    default="data/customer_orders.csv", help="Path to input CSV")
    p.add_argument("--checks",  default="checks/checks.yml",        help="Path to checks YAML")
    p.add_argument("--reports", default="reports/",                 help="Output directory for reports")
    return p.parse_args()


# ────────────────────────────────────────────────────────────────
def main():
    args = parse_args()

    for path, label in [(args.data, "CSV data"), (args.checks, "checks YAML")]:
        if not Path(path).exists():
            print(f"{RED}[ERROR] {label} not found: {path}{RESET}")
            sys.exit(1)

    load_csv_to_duckdb(args.data, DB_PATH, TABLE_NAME)
    scan   = run_soda_scan(args.checks, DB_PATH, TABLE_NAME)
    print_summary(scan)
    report = build_report_dict(scan)
    save_reports(report, args.reports)

    failed = report["failed"]
    if failed > 0:
        print(f"{RED}[RESULT] {failed} check(s) FAILED — see reports above.{RESET}")
        sys.exit(1)
    else:
        print(f"{GREEN}[RESULT] All checks PASSED. 🎉{RESET}")
        sys.exit(0)


if __name__ == "__main__":
    main()
