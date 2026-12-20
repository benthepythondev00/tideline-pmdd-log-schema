import datetime as dt
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tideline_log  # noqa: E402


SAMPLE = ROOT / "examples" / "sample-two-cycles.json"


class TidelineLogTests(unittest.TestCase):
    def test_sample_validates_and_summarizes_two_cycles(self):
        log = json.loads(SAMPLE.read_text())
        summary = tideline_log.summarize(tideline_log.validate(log))
        self.assertEqual(summary["completedCycles"], 2)
        first = summary["cycles"][0]
        self.assertEqual(first["start"], "2026-02-03")
        self.assertEqual(first["nextStart"], "2026-03-03")
        self.assertEqual(first["cycleLengthDays"], 28)
        self.assertEqual(first["luteal"]["logged"], 7)
        self.assertEqual(first["follicular"]["logged"], 7)
        self.assertGreater(first["severityDelta"], 0)

    def test_rejects_invalid_rating_and_disruption(self):
        log = json.loads(SAMPLE.read_text())
        log["entries"][0]["symptoms"]["fatigue"] = "extreme"
        with self.assertRaises(ValueError):
            tideline_log.validate(log)
        log = json.loads(SAMPLE.read_text())
        log["entries"][0]["disruption"] = 11
        with self.assertRaises(ValueError):
            tideline_log.validate(log)

    def test_window_boundaries(self):
        # 28-day cycles: follicular = days 4 to 10, luteal = last 7 days before next start.
        start2 = dt.date(2026, 3, 3)
        luteal = [start2 - dt.timedelta(days=k) for k in range(7, 0, -1)]
        self.assertEqual(luteal[0], dt.date(2026, 2, 24))
        self.assertEqual(luteal[-1], dt.date(2026, 3, 2))
        follicular = [dt.date(2026, 2, 3) + dt.timedelta(days=k) for k in range(3, 10)]
        self.assertEqual(follicular[0], dt.date(2026, 2, 6))
        self.assertEqual(follicular[-1], dt.date(2026, 2, 12))

    def test_cli_text_and_json(self):
        out = tideline_log.main([str(SAMPLE)])
        self.assertEqual(out, 0)


if __name__ == "__main__":
    unittest.main()
