"""
generate_data.py
Generates a realistic customer_orders CSV with intentional DQ issues.
Run once before the Soda scan: python scripts/generate_data.py
"""

import csv
import random
import os
from datetime import datetime, timedelta

random.seed(42)

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "customer_orders.csv")

STATUSES     = ["pending", "shipped", "delivered", "cancelled", "INVALID_STATUS", None]
REGIONS      = ["North", "South", "East", "West", None]
PRODUCTS     = ["Laptop", "Mouse", "Keyboard", "Monitor", "Headset", "Webcam"]

def random_date(start_days_ago: int = 90) -> str:
    base = datetime.today() - timedelta(days=random.randint(0, start_days_ago))
    return base.strftime("%Y-%m-%d")

def generate_rows(n: int = 500) -> list[dict]:
    rows = []
    for i in range(1, n + 1):
        row = {
            "order_id":      i,
            "customer_id":   random.randint(1000, 1099),
            "product":       random.choice(PRODUCTS),
            "quantity":      random.choice([random.randint(1, 50), -5, 0, 999, None]),
            "unit_price":    round(random.uniform(10.0, 2000.0), 2) if random.random() > 0.05 else None,
            "order_status":  random.choice(STATUSES),
            "order_date":    random_date() if random.random() > 0.04 else None,
            "region":        random.choice(REGIONS),
            "email":         f"user{random.randint(1,200)}@example.com" if random.random() > 0.06 else "not-an-email",
            "discount_pct":  round(random.uniform(0, 0.40), 3) if random.random() > 0.05 else round(random.uniform(1.5, 3.0), 3),
        }
        rows.append(row)

    # ── Inject deliberate duplicates (20 exact copies) ──────────────────────
    duplicates = random.choices(rows[:100], k=20)
    rows.extend(duplicates)
    random.shuffle(rows)
    return rows

def main():
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    rows = generate_rows()
    fieldnames = list(rows[0].keys())
    with open(OUTPUT_PATH, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"[generate_data] Wrote {len(rows)} rows → {OUTPUT_PATH}")

if __name__ == "__main__":
    main()
