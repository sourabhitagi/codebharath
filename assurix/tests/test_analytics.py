"""Analytics tests (Vikas): bottleneck numbers from data/past_cases.csv.
Run:  python -m unittest discover -s tests -v
"""
import csv
import os
import statistics
import unittest
from collections import defaultdict
from datetime import datetime

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                    "data", "ps2_mock_company", "history")


def hours(a, b):
    return (datetime.fromisoformat(b) - datetime.fromisoformat(a)
            ).total_seconds() / 3600


def load():
    with open(os.path.join(DATA, "past_cases.csv"), newline="",
              encoding="utf-8") as f:
        return list(csv.DictReader(f))


class TestBottleneckAnalytics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load()
        cls.per_step = defaultdict(lambda: {"wait": [], "work": []})
        cls.cases = defaultdict(list)
        for r in cls.rows:
            cls.per_step[r["step"]]["wait"].append(
                hours(r["became_ready_at"], r["work_started_at"]))
            cls.per_step[r["step"]]["work"].append(
                hours(r["work_started_at"], r["completed_at"]))
            cls.cases[r["case_id"]].append(r)

    def test_dataset_shape(self):
        self.assertEqual(len(self.cases), 300)
        self.assertEqual(len(self.rows), 2475)

    def test_waiting_dominates(self):
        wait = sum(sum(d["wait"]) for d in self.per_step.values())
        work = sum(sum(d["work"]) for d in self.per_step.values())
        share = 100 * wait / (wait + work)
        self.assertAlmostEqual(share, 98.7, delta=0.2)

    def test_finance_is_the_bottleneck(self):
        medians = {s: statistics.median(d["wait"])
                   for s, d in self.per_step.items() if "approval" in s}
        worst = max(medians, key=medians.get)
        self.assertEqual(worst, "finance_approval")
        self.assertAlmostEqual(medians[worst], 61.8, delta=1.0)
        work_min = statistics.median(
            self.per_step["finance_approval"]["work"]) * 60
        self.assertLess(work_min, 30)  # ~16 minutes of actual work

    def test_finance_over_48h_share(self):
        waits = self.per_step["finance_approval"]["wait"]
        share = 100 * sum(1 for w in waits if w > 48) / len(waits)
        self.assertAlmostEqual(share, 58.3, delta=0.5)

    def test_median_case_duration(self):
        durations = []
        for rs in self.cases.values():
            rs = sorted(rs, key=lambda r: r["became_ready_at"])
            durations.append(hours(rs[0]["became_ready_at"],
                                   rs[-1]["completed_at"]))
        self.assertAlmostEqual(statistics.median(durations) / 24, 6.1,
                               delta=0.2)


if __name__ == "__main__":
    unittest.main()
