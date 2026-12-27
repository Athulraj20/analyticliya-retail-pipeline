import sqlite3
import unittest

from pipeline import ROOT, connect, load, read_events, report


class Reconciliation(unittest.TestCase):
    def setUp(self):
        self.db = connect()
        self.addCleanup(self.db.close)
        self.rows = list(read_events(ROOT / "orders.csv"))

    def test_totals(self):
        load(self.db, self.rows)
        self.assertEqual(report(self.db), dict(arrivals=6, raw_sales=800,
                         orders=3, sales=300, profit=45, margin_pct=15))

    def test_replay_batch(self):
        load(self.db, self.rows[:4])
        load(self.db, self.rows[:4])
        self.assertEqual(report(self.db)["sales"], 350)
        self.assertEqual(report(self.db)["arrivals"], 4)
        load(self.db, self.rows[4:])
        self.assertEqual(report(self.db)["sales"], 300)

    def test_reverse_order(self):
        load(self.db, reversed(self.rows))
        self.assertEqual(report(self.db)["sales"], 300)

    def test_customer_grain(self):
        load(self.db, self.rows)
        self.assertEqual(self.db.execute(
            "SELECT * FROM customer_summary ORDER BY customer").fetchall(),
            [("A", 2, 150, 30, 20), ("B", 1, 150, 15, 10)])

    def test_failed_batch_rolls_back(self):
        load(self.db, self.rows[:1])
        with self.assertRaises(ValueError):
            load(self.db, [self.rows[1], (7, 101, 1, "A", 110, 10)])
        self.assertEqual(report(self.db)["arrivals"], 1)

    def test_reused_id(self):
        load(self.db, self.rows)
        with self.assertRaises(ValueError):
            load(self.db, [(1, 999, 1, "B", 100, 20)])

    def test_negative_sales(self):
        with self.assertRaises(sqlite3.IntegrityError):
            load(self.db, [(7, 105, 1, "B", -1, -1)])

    def test_zero_sales(self):
        load(self.db, [(7, 105, 1, "B", 0, 0)])
        self.assertIsNone(report(self.db)["margin_pct"])
