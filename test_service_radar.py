# test_service_radar.py
# Tests for service_radar.build_radar(). Run with:  python -m unittest test_service_radar
# (unittest ships with Python; pytest also collects these if you have it.)

import copy
import os
import unittest
from unittest import mock

import service_radar
from analyze import load_cars

HISTORY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fleet_history.csv")


def make_car(car_id: str, km_since_service: float, broke_down: int = 0) -> dict:
    """Build one history-shaped car; the other columns vary a little so scoring can run."""
    return {
        "car_id": car_id,
        "odometer_km": 50000.0 + km_since_service,
        "km_since_service": float(km_since_service),
        "avg_daily_km": 100.0 + km_since_service / 1000,
        "load_factor": 0.5,
        "age_years": 5.0,
        "broke_down": broke_down,
    }


def radar_with_risks(cars: list[dict], risks: dict[str, float]) -> list[dict]:
    """Run build_radar with fixed risk scores, so a test controls the risk exactly."""
    def fixed_risks(cars_to_score, effects):
        for car in cars_to_score:
            car["risk"] = risks[car["car_id"]]

    with mock.patch("service_radar.add_risk_scores", side_effect=fixed_risks):
        return service_radar.build_radar(cars)


class SortingTests(unittest.TestCase):
    def test_rows_are_sorted_highest_risk_first(self):
        cars = [make_car("A", 1000, 1), make_car("B", 2000, 1),
                make_car("C", 3000, 0), make_car("D", 4000, 0)]
        rows = radar_with_risks(cars, {"A": 10.0, "B": 90.0, "C": 50.0, "D": 70.0})
        self.assertEqual([row["car_id"] for row in rows], ["B", "D", "C", "A"])

    def test_real_history_is_sorted_and_scores_stay_between_0_and_100(self):
        cars = load_cars(HISTORY_FILE)
        rows = service_radar.build_radar(cars)
        risks = [row["risk"] for row in rows]
        self.assertEqual(len(rows), len(cars))
        self.assertEqual(risks, sorted(risks, reverse=True))
        self.assertGreaterEqual(min(risks), 0)
        self.assertLessEqual(max(risks), 100 + 1e-9)


class EarlyWarningTests(unittest.TestCase):
    def setUp(self):
        # LOW, EDGE and HIGH are well under the 80% rule; FLAGGED (13,000 km) is over it.
        cars = [make_car("LOW", 4000, 1), make_car("EDGE", 5000, 1),
                make_car("HIGH", 6000, 0), make_car("FLAGGED", 13000, 0)]
        risks = {"LOW": 59.9, "EDGE": 60.0, "HIGH": 80.0, "FLAGGED": 95.0}
        self.rows = {row["car_id"]: row for row in radar_with_risks(cars, risks)}

    def test_threshold_is_still_the_provisional_60(self):
        self.assertEqual(service_radar.EARLY_WARNING_RISK, 60.0)

    def test_risk_just_below_60_is_not_an_early_warning(self):
        self.assertFalse(self.rows["LOW"]["early_warning"])

    def test_risk_of_exactly_60_is_an_early_warning(self):
        self.assertTrue(self.rows["EDGE"]["early_warning"])

    def test_risk_above_60_is_an_early_warning(self):
        self.assertTrue(self.rows["HIGH"]["early_warning"])

    def test_a_car_the_80_percent_rule_already_flags_is_not_an_early_warning(self):
        self.assertTrue(self.rows["FLAGGED"]["flagged"])
        self.assertFalse(self.rows["FLAGGED"]["early_warning"])


class WearTests(unittest.TestCase):
    def setUp(self):
        cars = [make_car("A", 7500, 1), make_car("B", 14900, 1), make_car("C", 16000, 0),
                make_car("D", 11000, 0), make_car("E", 13000, 0)]
        self.rows = {row["car_id"]: row for row in service_radar.build_radar(cars)}

    def test_wear_is_a_percentage_of_the_15000_km_interval(self):
        self.assertAlmostEqual(self.rows["A"]["wear"], 50.0, delta=0.001)
        self.assertAlmostEqual(self.rows["B"]["wear"], 99.333, delta=0.001)
        self.assertAlmostEqual(self.rows["D"]["wear"], 73.333, delta=0.001)
        self.assertAlmostEqual(self.rows["E"]["wear"], 86.667, delta=0.001)

    def test_wear_above_100_percent_is_kept_not_capped(self):
        self.assertAlmostEqual(self.rows["C"]["wear"], 106.667, delta=0.001)

    def test_km_since_service_is_passed_through(self):
        self.assertEqual(self.rows["B"]["km_since_service"], 14900.0)

    def test_flagged_follows_the_80_percent_rule(self):
        flagged = {car_id: row["flagged"] for car_id, row in self.rows.items()}
        self.assertEqual(flagged, {"A": False, "B": True, "C": True, "D": False, "E": True})


class InputPreservationTests(unittest.TestCase):
    def test_build_radar_does_not_change_the_cars_it_is_given(self):
        cars = load_cars(HISTORY_FILE)
        before = copy.deepcopy(cars)
        service_radar.build_radar(cars)
        self.assertEqual(cars, before)       # same values, same order, and no "risk" key added


if __name__ == "__main__":
    unittest.main()
