# ─────────────────────────────────────────────────────────────────
#  Soda DQ POC — Makefile
#  Usage: make <target>
# ─────────────────────────────────────────────────────────────────

PYTHON   := python3
VENV     := venv
PIP      := $(VENV)/bin/pip
PY       := $(VENV)/bin/python
PYTEST   := $(VENV)/bin/pytest

.PHONY: all install data run test clean reset help

all: install data run       ## Full pipeline: install → generate data → run checks

## ── Environment ─────────────────────────────────────────────────
install:                    ## Create venv and install dependencies
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt
	@echo "\n✔  Environment ready. Activate with: source venv/bin/activate"

## ── Data generation ─────────────────────────────────────────────
data:                       ## Generate sample CSV with DQ issues
	$(PY) scripts/generate_data.py

## ── Run checks ──────────────────────────────────────────────────
run:                        ## Run Soda DQ scan and generate reports
	$(PY) run_checks.py

run-verbose:                ## Run scan with full Soda log output
	$(PY) run_checks.py 2>&1 | tee reports/scan.log

## ── Tests ───────────────────────────────────────────────────────
test:                       ## Run pytest suite
	$(PYTEST) tests/ -v --tb=short

test-cov:                   ## Run tests with coverage report
	$(PYTEST) tests/ -v --cov=. --cov-report=term-missing --cov-report=html

## ── Cleanup ─────────────────────────────────────────────────────
clean:                      ## Remove reports and temp SQLite files
	rm -rf reports/*.json reports/*.html reports/scan.log
	rm -f /tmp/soda_poc*.db
	@echo "✔  Reports and temp files cleaned."

reset:                      ## Full reset: remove venv, data, reports
	rm -rf $(VENV) data/customer_orders.csv reports/ .pytest_cache __pycache__
	find . -name "*.pyc" -delete
	@echo "✔  Full reset done. Run 'make install' to start fresh."

## ── Help ────────────────────────────────────────────────────────
help:                       ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	  awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'
