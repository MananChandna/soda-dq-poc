# 🧪 Soda Data Quality POC

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Soda Core](https://img.shields.io/badge/Soda_Core-3.3.3-00B4D8?logo=databricks&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)
![CI](https://github.com/YOUR_USERNAME/soda-dq-poc/actions/workflows/soda-checks.yml/badge.svg)

> A production-style Proof of Concept demonstrating **Soda Core** data quality
> checks on a local SQLite dataset — no cloud account required.

---

## 📐 Architecture
```
CSV (with DQ issues)
       │
       ▼
SQLite (in-memory via pandas)
       │
       ▼
Soda Core Scan  ←──  checks/checks.yml
       │
       ├── Console (colour-coded summary)
       ├── reports/soda_report.json
       └── reports/soda_report.html
```

---

## 🏗️ Project Structure
```
soda-dq-poc/
├── .github/workflows/soda-checks.yml   # CI pipeline
├── checks/checks.yml                   # Soda CL check definitions
├── data/customer_orders.csv            # Sample dataset (generated)
├── reports/                            # Auto-generated scan output
├── scripts/generate_data.py            # Dataset generator
├── tests/test_checks.py                # pytest suite
├── .gitignore
├── Makefile
├── README.md
├── requirements.txt
└── run_checks.py                       # Main entry point
```

---

## 🚀 Quick Start

### 1 — Clone & set up environment
```bash
git clone https://github.com/YOUR_USERNAME/soda-dq-poc.git
cd soda-dq-poc
make install
source venv/bin/activate
```

### 2 — Generate sample data
```bash
make data
# → data/customer_orders.csv (520 rows, intentional DQ issues)
```

### 3 — Run checks
```bash
make run
```

### 4 — View HTML report
```bash
xdg-open reports/soda_report.html    # Ubuntu
```

### 5 — Run tests
```bash
make test
```

---

## ✅ Checks Implemented

| Category      | Check                                  |
|---------------|----------------------------------------|
| Volume        | `row_count` > 100 and < 10,000         |
| Completeness  | `missing_count` on key columns         |
| Uniqueness    | `duplicate_count(order_id) = 0`        |
| Validity      | `invalid_count` on status / region     |
| Range         | `min/max` on quantity, price, discount |
| Format        | `email` format validation              |
| Freshness     | `freshness(order_date) < 95d`          |

---

## 📊 Sample Output
```
[1/4] Loading CSV → SQLite …
      Rows: 520  |  Columns: [order_id, customer_id, …]
      ✔  Table 'customer_orders' written to SQLite.

[2/4] Running Soda scan …

[3/4] Scan results
──────────────────────────────────────────────────────────────────
  ✔ [PASS]  Table must have more than 100 rows
  ✔ [PASS]  order_id must never be null
  ✘ [FAIL]  order_id must be unique (no duplicates)
  ✘ [FAIL]  order_status must be a known value
  ✘ [FAIL]  quantity must be at least 1
  ✘ [FAIL]  discount_pct must be <= 1 (i.e. ≤ 100%)
  ✔ [PASS]  Most recent order_date must be within 95 days
  … (and more)
──────────────────────────────────────────────────────────────────
  Total: 16  |  Passed: 9  |  Failed: 7  |  Warned: 0

[4/4] Saving reports → reports/
      ✔  JSON  → reports/soda_report.json
      ✔  HTML  → reports/soda_report.html
```

> 📸 *(Replace this section with a screenshot of your HTML report)*

---

## 🔧 Makefile Targets

| Target       | Description                             |
|--------------|-----------------------------------------|
| `make all`   | install → generate data → run checks   |
| `make install` | Create venv and install deps          |
| `make data`  | Generate sample CSV                     |
| `make run`   | Run Soda scan                           |
| `make test`  | Run pytest suite                        |
| `make clean` | Remove reports and temp files           |
| `make reset` | Full reset (venv, data, reports)        |

---

## 📦 Requirements

- Ubuntu 22.04 LTS (or any Linux)
- Python 3.10+
- No Docker, no Soda Cloud account

---

## 📜 License

MIT © YOUR_NAME
