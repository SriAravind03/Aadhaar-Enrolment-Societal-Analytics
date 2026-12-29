import json
import sys
import unittest
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from analysis import district_pressure, migration_clusters, time_trends
from anomaly import detect_anomalies
from build_site_data import district_key, main, pick_input
from forecast import forecast_demand
from preprocess import load_and_clean

HEADER = "date,state,district,pincode,age_0_5,age_5_17,age_18_greater\n"
NORTH = "02-03-2025, North ,Central,001234,1,2,0\n"
SOUTH = "2025-03-02,South,Central,41234,3,4,0\n"


def load(rows):
    return load_and_clean(StringIO(HEADER + rows))


class AnalyticsTests(unittest.TestCase):
    def test_dates_counts_and_identifiers(self):
        df = load(NORTH + SOUTH + NORTH.replace("1,2,0", "-1,2,0") +
                  NORTH.replace("1,2,0", "1,,0") + NORTH.replace("02-03", "31-02") +
                  NORTH.replace("001234", "unknown"))
        self.assertEqual(4, df.attrs["skipped_rows"])
        self.assertEqual(["North", "South"], df.state.tolist())
        self.assertEqual(["001234", "41234"], df.pincode.tolist())
        trend = time_trends(df)
        self.assertEqual(["2025-03-02"], trend.date.dt.strftime("%Y-%m-%d").tolist())
        self.assertEqual([10], trend.total.tolist())

    def test_no_usable_input(self):
        with self.assertRaisesRegex(ValueError, "Missing columns.*district"):
            load_and_clean(StringIO("date,state\n"))
        with self.assertRaisesRegex(ValueError, "No usable rows"):
            load(NORTH.replace("1,2,0", "0.5,2,0"))

    def test_same_district_name(self):
        df = load(NORTH + SOUTH)
        pressure = district_pressure(df)
        self.assertEqual({"Central (North)": 3, "Central (South)": 7},
                         dict(zip(pressure.district, pressure.total)))
        self.assertEqual([0, 2], migration_clusters(df).cluster.tolist())

    def test_one_day_and_constant_inputs(self):
        df = load(NORTH * 4)
        self.assertEqual([1], migration_clusters(df).cluster.tolist())
        self.assertTrue(forecast_demand(df).empty)
        self.assertTrue(detect_anomalies(df).empty)
        self.assertNotIn("anomaly", df)

    def test_detection_keeps_input_columns(self):
        df = load(NORTH * 40 + SOUTH)
        flags = detect_anomalies(df)
        self.assertNotIn("anomaly", df)
        self.assertEqual(["South"], flags.state.tolist())

    def test_site_default_is_public_sample(self):
        self.assertEqual("sample_aadhaar.csv", Path(pick_input(None)).name)

    def test_build_retains_both_districts(self):
        with TemporaryDirectory() as folder:
            source = Path(folder) / "fixture.csv"
            target = Path(folder) / "data.js"
            source.write_text(HEADER + NORTH + SOUTH, encoding="utf-8")
            with patch.object(sys, "argv", ["build", "--input", str(source), "--output", str(target)]):
                main()
            text = target.read_text(encoding="utf-8")
            views = json.loads(text.split(" = ", 1)[1].strip().rstrip(";"))["scenarios"]
            self.assertEqual(5, len(views))
            north = views[district_key("North", "Central")]
            south = views[district_key("South", "Central")]
            self.assertEqual(3, north["kpi"]["total"])
            self.assertEqual(7, south["kpi"]["total"])
            self.assertEqual("001234", north["clusters"][0][0])
            self.assertEqual([], south["forecast"]["v"])


if __name__ == "__main__":
    unittest.main()
