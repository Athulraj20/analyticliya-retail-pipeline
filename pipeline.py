"""Reconcile synthetic order snapshots with Python 3.10+ and SQLite."""
import csv
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FIELDS = "arrival,order_id,revision,customer,sales,profit".split(",")


def read_events(path):
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream)
        if next(reader, None) != FIELDS:
            raise ValueError("Unexpected CSV columns")
        for arrival, order, version, customer, sales, profit in reader:
            yield (int(arrival), int(order), int(version), customer.strip(),
                   int(sales), int(profit))


def connect():
    db = sqlite3.connect(":memory:")
    db.executescript((ROOT / "model.sql").read_text(encoding="utf-8"))
    return db


def load(db, events):
    """Accept exact retries. Roll back the entire batch on ambiguity."""
    with db:
        for row in events:
            existing = db.execute("SELECT * FROM events WHERE arrival = ?", (row[0],)).fetchone()
            if existing is not None:
                if existing != row:
                    raise ValueError("Arrival ID reused with different data")
                continue
            prior = db.execute(
                "SELECT customer, sales, profit FROM events WHERE order_id=? AND revision=?",
                row[1:3],
            ).fetchone()
            if prior is not None and prior != row[3:]:
                raise ValueError("Conflicting order revision")
            db.execute("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?)", row)


def report(db):
    arrivals, raw = db.execute("SELECT COUNT(*), SUM(sales) FROM events").fetchone()
    orders, sales, profit, margin = db.execute("""
        SELECT COUNT(*), SUM(sales), SUM(profit),
               ROUND(100.0 * SUM(profit) / NULLIF(SUM(sales), 0), 2)
        FROM current_orders
    """).fetchone()
    return dict(arrivals=arrivals, raw_sales=raw, orders=orders, sales=sales,
                profit=profit, margin_pct=margin)


if __name__ == "__main__":
    db = connect()
    try:
        load(db, read_events(ROOT / "orders.csv"))
        print(json.dumps(report(db), indent=2))
        for row in db.execute("SELECT * FROM customer_summary ORDER BY customer"):
            customer, count, sales, profit, margin = row
            pct = "N/A" if margin is None else f"{margin:.2f}%"
            print(f"Customer {customer} | orders {count} | sales {sales} | profit {profit} | margin {pct}")
    finally:
        db.close()
