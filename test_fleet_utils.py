# test_fleet_utils.py
from fleet_utils import km_to_miles


def test_km_to_miles_converts_100_km():
    # 100 km is about 62.1371 miles. The old factor (1.609) gave 160.9.
    assert abs(km_to_miles(100) - 62.1371) < 0.001
