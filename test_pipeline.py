import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from pipeline import clean, generate, rollup, reconcile, stock_sources, run


class RetailTests(unittest.TestCase):
    def test_latest_revision_wins_even_after_reordering(self):
        raw = generate()
        rows, counts = clean(raw)
        self.assertEqual(clean(raw[::-1]), (rows, counts))
        self.assertEqual(counts["duplicates"], 12)
        self.assertEqual(counts["superseded"], 18)
        self.assertEqual(len(rows), 1674)
        self.assertEqual(sum(counts.values()), 33)
        original = next(r for r in raw if r["ticket"] == "D25-Douyin-ST-100" and r["revision"] == 1)
        self.assertIn(("2026-05-25", "Douyin", "ST-100", original["units"]-2,
                       (original["units"]-2)*original["price"]), rows)

    def test_empty_channel_keeps_position(self):
        daily, weeks = rollup([("2026-05-04","JD","ST-100",1,119)])
        self.assertEqual(daily[0][1:], [0,0,119])
        self.assertEqual(weeks[-1], ["2026-W22",0,0,0])

    def test_inventory_excludes_inbound(self):
        inputs = stock_sources()
        stocks = reconcile([], inputs)
        for r in stocks:
            self.assertEqual(r[1]+r[2], r[3])
            self.assertIsNone(r[-1])
        inputs[0].pop("ST-100")
        with self.assertRaises(ValueError):
            reconcile([], inputs)

    def test_conflict_fails_closed(self):
        item = generate()[0]
        with self.assertRaises(ValueError):
            clean([item, dict(item, price=1)])

    def test_repeatable_export_and_balance(self):
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            audit = run(d)
            before = {p.name: p.read_bytes() for p in d.iterdir()}
            self.assertEqual(audit["daily_difference"], 0)
            self.assertEqual(audit["weekly_difference"], 0)
            with (d/"daily.csv").open("a") as f:
                f.write("obsolete row")
            run(d)
            self.assertEqual(before, {p.name: p.read_bytes() for p in d.iterdir()})


if __name__ == "__main__":
    unittest.main()
