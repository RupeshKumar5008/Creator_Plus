import unittest
from report_data import month_bounds, monthly_summary


class MonthlySummaryTests(unittest.TestCase):
    def test_year_boundary(self):
        previous, current = month_bounds("2027-01")
        self.assertEqual(previous.isoformat(), "2026-12-01")
        self.assertEqual(current.isoformat(), "2027-01-01")

    def test_invalid_month(self):
        for month in ("2027-13", "2027-1", "", "not-a-month"):
            with self.subTest(month=month), self.assertRaises(ValueError):
                month_bounds(month)

    def test_deduplication_and_monthly_metrics(self):
        reports = [
            ("YouTube", [{"date": "2026-12-31", "title": "A", "views": 10},
                         {"date": "2027-01-02", "title": "B", "views": 20, "ctr": 4}]),
            ("YouTube", [{"date": "2027-01-02", "title": "B", "views": 30, "ctr": 6}]),
            ("Instagram", [{"date": "2027-01-02", "title": "B", "views": 5}]),
        ]
        result = monthly_summary(reports, "2027-01")
        self.assertEqual(result["previous"]["views"], 10)
        self.assertEqual(result["current"]["videos"], 2)
        self.assertEqual(result["current"]["views"], 35)
        self.assertEqual(result["current"]["ctr"], 6)
        self.assertIsNone(result["current"]["avg_seconds"])
        self.assertEqual(result["top_videos"][0]["views"], 30)

    def test_empty_data(self):
        result = monthly_summary([], "2027-01")
        self.assertEqual(result["current"]["videos"], 0)
        self.assertEqual(result["top_videos"], [])


if __name__ == "__main__":
    unittest.main()
