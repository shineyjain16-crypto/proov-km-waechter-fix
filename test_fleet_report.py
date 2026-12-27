# test_fleet_report.py
from fleet_report import fleet_summary

SAMPLE = [
    {"id": "VOS-4471", "odometer": 14900, "last_service_km": 0},
    {"id": "VOS-2210", "odometer": 48400, "last_service_km": 45000},
]


def test_summary_counts_due_cars():
    # Only VOS-4471 is nearly worn, so exactly one car is due.
    assert fleet_summary(SAMPLE)["due"] == 1


def test_summary_does_not_crash_on_missing_reading():
    # VOS-7788 has no "last_service_km" reading (like in fleet_sample.json).
    fleet = SAMPLE + [{"id": "VOS-7788", "odometer": 92000}]
    summary = fleet_summary(fleet)
    assert summary["count"] == 3                       # the car is still part of the fleet
    assert summary["due"] == 1                         # and is not falsely flagged
    assert abs(summary["average_wear"] - 61.0) < 0.01  # but it is left out of the average


def test_average_wear_is_not_floored():
    fleet = [
        {"id": "A", "odometer": 14900, "last_service_km": 0},
        {"id": "B", "odometer": 3000, "last_service_km": 0},
    ]
    assert abs(fleet_summary(fleet)["average_wear"] - 59.67) < 0.01


def test_average_wear_is_zero_when_no_car_has_a_reading():
    summary = fleet_summary([{"id": "VOS-7788", "odometer": 92000}])
    assert summary["average_wear"] == 0.0
