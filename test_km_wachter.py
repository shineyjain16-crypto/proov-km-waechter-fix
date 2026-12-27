# test_km_wachter.py
from km_wachter import needs_service, wear_percent


def test_almost_due_car_is_flagged():
    # A car at 14,900 of its 15,000 km window is about 99% worn and MUST be flagged.
    assert needs_service({"id": "VOS-4471", "odometer": 14900, "last_service_km": 0}) is True


def test_missing_reading_is_not_treated_as_zero():
    # A car with NO last-service reading must not be treated as fully worn.
    assert needs_service({"id": "VOS-7788", "odometer": 92000}) is False


def test_wear_percent_is_not_floored():
    # 14,900 of 15,000 km is about 99.33% worn, not 0%.
    assert abs(wear_percent(14900, 15000) - 99.33) < 0.01


def test_wear_percent_half_interval():
    assert wear_percent(7500, 15000) == 50


def test_wear_percent_zero_km():
    assert wear_percent(0, 15000) == 0


def test_car_at_exactly_80_percent_is_flagged():
    # 12,000 km is exactly 80% of 15,000 km, and the rule is "80 percent or more".
    assert needs_service({"id": "A", "odometer": 12000, "last_service_km": 0}) is True


def test_car_just_below_80_percent_is_not_flagged():
    assert needs_service({"id": "B", "odometer": 11999, "last_service_km": 0}) is False


def test_zero_reading_is_different_from_missing_reading():
    # last_service_km = 0 is a real reading; a missing key is not.
    with_zero = {"id": "C", "odometer": 14900, "last_service_km": 0}
    without = {"id": "C", "odometer": 14900}
    assert needs_service(with_zero) is True
    assert needs_service(without) is False
