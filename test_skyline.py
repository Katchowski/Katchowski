import unittest
import xml.etree.ElementTree as ET
from datetime import date, timedelta

import skyline


class SkylineTests(unittest.TestCase):
    def test_last_month_crosses_year_boundary(self):
        start = date(2025, 12, 1)
        days = {start + timedelta(days=i): i for i in range(35)}
        recent = skyline.month(days, start + timedelta(days=34))
        self.assertEqual(list(recent.values()), list(range(5, 35)))
        self.assertEqual(max(recent), date(2026, 1, 4))

    def test_incomplete_calendar_is_not_silently_zero_filled(self):
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            skyline.month({}, date(2026, 1, 1))

    def test_render_marks_zeroes_and_rescales_peak(self):
        dates = [date(2026, 1, 1) + timedelta(days=i) for i in range(30)]
        for peak in [0, 1, 92, 1100]:
            days = dict.fromkeys(dates, 0)
            days[dates[4]] = peak
            for compact in [False, True]:
                graphic = ET.fromstring(skyline.render(days, peak + 3, compact))
                marks = graphic.findall(".//*[@data-day]")
                self.assertEqual([m.get("data-day") for m in marks], list(map(str, dates)))
                self.assertEqual(marks[4].get("data-count"), str(peak))
                self.assertEqual(len(graphic.findall(".//*[@class='tower']")), int(peak > 0))
                self.assertIn(f"{peak:,} contribution", graphic.findtext("{*}desc"))

    def test_refresh_only_replaces_marked_content(self):
        before = "intro\n<!-- skyline -->\nold\n<!-- /skyline -->\nend\n"
        revised = skyline.update_readme(before, "9 contributions")
        self.assertIn('alt="9 contributions"', revised)
        self.assertTrue(revised.startswith("intro\n<!-- skyline -->"))
        self.assertTrue(revised.endswith("<!-- /skyline -->\nend\n"))
        self.assertEqual(skyline.update_readme(revised, "9 contributions"), revised)
        for broken in ("", before * 2, "<!-- /skyline --><!-- skyline -->"):
            with self.assertRaises(ValueError):
                skyline.update_readme(broken, "9 contributions")

    def test_bad_counts_block_publication(self):
        today = date(2026, 2, 1)
        days = {today - timedelta(days=i): 1 for i in range(365)}
        skyline.validate(days, 365, today)
        for bad, total in [(days, 364), ({**days, today: -1}, 363), ({}, 0)]:
            with self.assertRaises(ValueError):
                skyline.validate(bad, total, today)

    def test_readme_includes_narrow_tablet_layout(self):
        section = skyline.update_readme("<!-- skyline --><!-- /skyline -->", "stats")
        self.assertIn("(min-width: 768px) and (max-width: 960px)", section)


if __name__ == "__main__":
    unittest.main()