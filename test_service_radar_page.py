# test_service_radar_page.py
# Tests for the ServiceRadar page. Run with:  python -m unittest test_service_radar_page

import unittest
from html.parser import HTMLParser

from analyze import load_cars
from fleet_report import fleet_summary
from service_radar import (
    HISTORY_FILE, bar, build_page, build_radar, number, render_page, to_fleet_car, whole,
)

SUMMARY = {"count": 1, "due": 0, "average_wear": 50.0, "early_warning": 0}
NON_FINITE = (float("nan"), float("inf"), float("-inf"))


def make_row(car_id="VOS-1", risk=50.0, wear=50.0, km_since_service=7500.0,
             flagged=False, early_warning=False, broke_down=False) -> dict:
    """Build one radar row, in the shape build_radar returns."""
    return {
        "car_id": car_id,
        "risk": risk,
        "wear": wear,
        "km_since_service": km_since_service,
        "flagged": flagged,
        "early_warning": early_warning,
        "broke_down": broke_down,
    }


class TableReader(HTMLParser):
    """Collect the text of every <td> cell, row by row. Header rows have no <td> and stay empty."""

    def __init__(self):
        super().__init__()
        self.rows = []
        self._in_cell = False

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.rows.append([])
        elif tag == "td":
            self.rows[-1].append("")
            self._in_cell = True

    def handle_endtag(self, tag):
        if tag == "td":
            self._in_cell = False

    def handle_data(self, data):
        if self._in_cell:
            self.rows[-1][-1] += data


def table_cells(page: str) -> list[list[str]]:
    """Return the cell texts of every data row in the page's table."""
    reader = TableReader()
    reader.feed(page)
    return [cells for cells in reader.rows if cells]


class WearBarTests(unittest.TestCase):
    def test_bar_stops_at_100_percent(self):
        self.assertIn("width:100%", bar(250.0, "wear"))

    def test_bar_stops_at_0_percent(self):
        self.assertIn("width:0%", bar(-5.0, "wear"))

    def test_bar_follows_the_value_in_between(self):
        self.assertIn("width:50%", bar(50.0, "wear"))

    def test_bar_treats_nan_as_empty(self):
        self.assertIn("width:0%", bar(float("nan"), "wear"))

    def test_bar_accepts_only_the_risk_and_wear_kinds(self):
        self.assertIn('class="bar risk"', bar(50.0, "risk"))
        self.assertIn('class="bar wear"', bar(50.0, "wear"))

    def test_bar_rejects_any_other_kind(self):
        for bad in ("", "Risk", "WEAR", "wear ", "other", 'wear"><script>', None, 5):
            with self.subTest(kind=bad):
                with self.assertRaises(ValueError):
                    bar(50.0, bad)

    def test_page_uses_only_the_two_bar_kinds(self):
        page = render_page([make_row()], SUMMARY)
        self.assertEqual(page.count('class="bar risk"'), 1)
        self.assertEqual(page.count('class="bar wear"'), 1)
        self.assertEqual(page.count('class="bar '), 2)

    def test_wear_above_100_draws_a_full_bar_but_shows_the_real_number(self):
        page = render_page([make_row(wear=104.4)], SUMMARY)
        self.assertIn('<span class="bar wear"><span style="width:100%"></span></span> 104.4%', page)

    def test_rendering_does_not_change_the_row_values(self):
        rows = [make_row(wear=104.4)]
        render_page(rows, SUMMARY)
        self.assertEqual(rows[0]["wear"], 104.4)


class NumberSafetyTests(unittest.TestCase):
    BAD = "<script>alert(1)</script>"

    def test_number_formats_real_numbers(self):
        self.assertEqual(number(3.14159, ".1f"), "3.1")
        self.assertEqual(number(14900, ",.0f"), "14,900")

    def test_whole_formats_counts_and_ranks(self):
        self.assertEqual(whole(7), "7")
        self.assertEqual(whole(7.0), "7")

    def test_text_in_a_number_place_raises_instead_of_reaching_the_page(self):
        for bad_row in (make_row(risk=self.BAD), make_row(wear=self.BAD),
                        make_row(km_since_service=self.BAD)):
            with self.assertRaises(ValueError):
                render_page([bad_row], SUMMARY)
        for key in SUMMARY:
            with self.assertRaises(ValueError):
                render_page([make_row()], {**SUMMARY, key: self.BAD})
        with self.assertRaises(ValueError):
            bar(self.BAD, "wear")

    def test_a_missing_number_raises(self):
        with self.assertRaises(TypeError):
            render_page([make_row(wear=None)], SUMMARY)

    def test_number_rejects_nan_and_infinity(self):
        for bad in NON_FINITE + ("nan", "inf", "-inf"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    number(bad, ".1f")

    def test_number_still_accepts_zero_and_negative_numbers(self):
        self.assertEqual(number(0, ".1f"), "0.0")
        self.assertEqual(number(-2.5, ".1f"), "-2.5")

    def test_whole_rejects_nan_and_infinity(self):
        for bad in NON_FINITE + ("nan", "inf", "-inf"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    whole(bad)

    def test_whole_rejects_fractions_instead_of_truncating(self):
        for bad in (7.5, 7.9, 0.1, -2.5, "7.5"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    whole(bad)

    def test_whole_accepts_whole_numbers_in_any_form(self):
        self.assertEqual(whole(0), "0")
        self.assertEqual(whole(120), "120")
        self.assertEqual(whole(120.0), "120")
        self.assertEqual(whole("32"), "32")

    def test_nan_is_drawn_as_an_empty_bar_but_never_shown_as_a_label(self):
        self.assertIn("width:0%", bar(float("nan"), "wear"))
        with self.assertRaises(ValueError):
            number(float("nan"), ".1f")

    def test_non_finite_numbers_never_reach_the_page(self):
        for bad in NON_FINITE:
            with self.subTest(bad=bad):
                for bad_row in (make_row(risk=bad), make_row(wear=bad),
                                make_row(km_since_service=bad)):
                    with self.assertRaises(ValueError):
                        render_page([bad_row], SUMMARY)
                for key in SUMMARY:
                    with self.assertRaises(ValueError):
                        render_page([make_row()], {**SUMMARY, key: bad})

    def test_a_count_that_is_not_a_whole_number_raises(self):
        for key in ("count", "due", "early_warning"):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    render_page([make_row()], {**SUMMARY, key: 2.5})


class RenderPageTests(unittest.TestCase):
    def test_page_says_the_score_is_a_ranking_aid_not_a_prediction(self):
        page = render_page([make_row()], SUMMARY)
        self.assertIn("ranking aid, not a proven breakdown prediction", page)

    def test_summary_numbers_are_shown(self):
        summary = {"count": 120, "due": 32, "average_wear": 55.5, "early_warning": 8}
        page = render_page([make_row()], summary)
        self.assertIn("<b>120</b>cars", page)
        self.assertIn("<b>32</b>due under the 80% rule", page)
        self.assertIn("<b>55.5%</b>average wear", page)
        self.assertIn("<b>8</b>early warnings", page)

    def test_early_warning_rows_are_marked(self):
        rows = [make_row("EARLY-1", early_warning=True), make_row("PLAIN-1")]
        page = render_page(rows, SUMMARY)
        self.assertIn('<tr class="early">', page)
        self.assertIn('<tr class="">', page)
        self.assertIn("<td>EARLY</td>", page)

    def test_car_ids_are_escaped(self):
        page = render_page([make_row("<script>alert(1)</script>")], SUMMARY)
        self.assertNotIn("<script>", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertEqual(table_cells(page)[0][1], "<script>alert(1)</script>")   # shown as text

    def test_page_loads_nothing_from_outside(self):
        page = render_page([make_row()], SUMMARY)
        for outside in ("http://", "https://", "<script", "<link", "src="):
            self.assertNotIn(outside, page)


class BuildPageTests(unittest.TestCase):
    def setUp(self):
        self.cars = load_cars(HISTORY_FILE)
        self.rows = build_radar(self.cars)
        self.page = build_page()

    def test_page_has_one_table_row_per_car_in_ranking_order(self):
        cells = table_cells(self.page)
        self.assertEqual(len(cells), len(self.cars))
        self.assertEqual([row[1] for row in cells], [row["car_id"] for row in self.rows])

    def test_summary_matches_the_rows(self):
        due = sum(row["flagged"] for row in self.rows)
        early = sum(row["early_warning"] for row in self.rows)
        self.assertIn(f"<b>{len(self.cars)}</b>cars", self.page)
        self.assertIn(f"<b>{due}</b>due under the 80% rule", self.page)
        self.assertIn(f"<b>{early}</b>early warnings", self.page)

    def test_displayed_average_wear_matches_fleet_summary(self):
        expected = fleet_summary([to_fleet_car(car) for car in self.cars])["average_wear"]
        self.assertIn(f"<b>{expected:.1f}%</b>average wear", self.page)

    def test_a_car_over_100_percent_wear_shows_its_real_wear(self):
        worn = [row for row in self.rows if row["wear"] > 100]
        self.assertTrue(worn, "the history should contain a car over 100% wear")
        self.assertIn(
            f'<span class="bar wear"><span style="width:100%"></span></span> {worn[0]["wear"]:.1f}%',
            self.page,
        )


if __name__ == "__main__":
    unittest.main()
