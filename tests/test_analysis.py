import tempfile
import unittest
from pathlib import Path
import sys
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from generate_data import generate
from analyze import load_calls, summarize, cargo_summary

class TestPortPerformance(unittest.TestCase):
    def load(self, frame):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)/"calls.csv"
            frame.to_csv(p,index=False)
            return load_calls(p)

    def test_deterministic_dataset(self):
        pd.testing.assert_frame_equal(generate(20,42),generate(20,42))

    def test_known_kpis(self):
        frame = generate(1)
        frame.loc[0, ["arrival_utc","planned_berth_utc","berth_utc","departure_utc"]] = [
            pd.Timestamp("2025-01-01 00:00"), pd.Timestamp("2025-01-01 02:00"),
            pd.Timestamp("2025-01-01 04:00"), pd.Timestamp("2025-01-01 14:00")]
        d = self.load(frame)
        self.assertEqual(d.waiting_hours.iloc[0],4)
        self.assertEqual(d.service_hours.iloc[0],10)
        self.assertEqual(d.turnaround_hours.iloc[0],14)
        self.assertTrue(d.on_time.iloc[0])

    def test_validation(self):
        frame = generate(2)
        frame.loc[1,"call_id"] = frame.loc[0,"call_id"]
        with self.assertRaisesRegex(ValueError,"unique"):
            self.load(frame)

    def test_aggregation_preserves_calls_and_units(self):
        d = self.load(generate(100))
        self.assertEqual(summarize(d,["port"]).calls.sum(),100)
        c = cargo_summary(d)
        self.assertEqual(c.calls.sum(),100)
        self.assertTrue((c.cargo_per_berth_hour > 0).all())
        self.assertTrue((c.loc[c.vessel_type=="Container","cargo_unit"]=="TEU").all())

if __name__ == "__main__":
    unittest.main()
