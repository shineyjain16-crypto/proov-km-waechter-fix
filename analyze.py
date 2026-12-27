# analyze.py
# SUMMARY: km since service is the main breakdown signal, then daily km and load; mileage and age show none.
# WHY: broken-down cars had 11,678 vs 7,261 km since service, 160 vs 131 km/day, load 0.60 vs 0.51.
#
# Make KM-Waechter smarter. The 80% rule only warns you once a car is nearly worn. Here you find
# which cars are most likely to break down SOON, from their history, and rank them by risk, so the
# fleet team fixes the risky ones first.
#
# fleet_history.csv has one row per car (120 of them) and a "broke_down" column (1 = it later
# broke down).
#
# How the risk score works (a score from 0 to 100; 100 is the highest risk, and a car only gets
# there if it is the most extreme in every column used):
#   1. Split the cars into "broke down" and "did not".
#   2. For each column, measure how far apart the two group averages are, in units of the normal
#      spread of that column (the "effect size", Cohen's d).
#   3. Keep only the columns with an effect of at least MIN_EFFECT. The rest do not separate.
#   4. Each kept column gets a weight in proportion to its effect size (weights add up to 1).
#   5. A car's score is the weighted sum of where it sits between the lowest and the highest
#      value in the fleet for each kept column (0 = lowest, 1 = highest), times 100.
#
# Read the result with care: it ranks cars so the team knows who to look at first. It is not a
# forecast. In a rough hold-out test the score found about as many breakdowns as km_since_service
# alone (54% vs 58%), and daily km and load move together (correlation about 0.88).

import csv
import statistics

from km_wachter import SERVICE_INTERVAL_KM, WARN_AT_PERCENT, wear_percent

COLUMNS = ["odometer_km", "km_since_service", "avg_daily_km", "load_factor", "age_years"]
MIN_EFFECT = 0.3                        # a column "separates" the groups at this effect size or more


def load_cars(path: str = "fleet_history.csv") -> list[dict]:
    """Read the history file; the numeric columns become numbers."""
    with open(path, newline="") as f:
        cars = list(csv.DictReader(f))
    for car in cars:
        for column in COLUMNS:
            car[column] = float(car[column])
        car["broke_down"] = int(car["broke_down"])
    return cars


def effect_size(broke: list[float], ok: list[float]) -> float:
    """Return how far apart the two group averages are, in units of the pooled spread."""
    pooled_variance = (
        (len(broke) - 1) * statistics.variance(broke) + (len(ok) - 1) * statistics.variance(ok)
    ) / (len(broke) + len(ok) - 2)
    if pooled_variance == 0:            # every value is the same, so nothing can separate the groups
        return 0.0
    return (statistics.mean(broke) - statistics.mean(ok)) / pooled_variance ** 0.5


def compare_columns(cars: list[dict]) -> dict[str, float]:
    """Print both groups side by side; return the effect size of each column that separates."""
    effects = {}
    print(f"{'column':<17}{'broke down':>12}{'did not':>12}{'difference':>12}{'effect':>8}  verdict")
    for column in COLUMNS:
        broke = [car[column] for car in cars if car["broke_down"] == 1]
        ok = [car[column] for car in cars if car["broke_down"] == 0]
        effect = effect_size(broke, ok)
        separates = abs(effect) >= MIN_EFFECT
        difference = statistics.mean(broke) - statistics.mean(ok)
        verdict = "SEPARATES" if separates else "no real difference"
        print(
            f"{column:<17}{statistics.mean(broke):>12,.2f}{statistics.mean(ok):>12,.2f}"
            f"{difference:>12,.2f}{effect:>8.2f}  {verdict}"
        )
        if separates:
            effects[column] = effect
    return effects


def usable_columns(cars: list[dict], effects: dict[str, float]) -> dict[str, float]:
    """Drop columns whose value is the same for every car, because they cannot tell cars apart."""
    return {
        column: effect
        for column, effect in effects.items()
        if min(car[column] for car in cars) != max(car[column] for car in cars)
    }


def add_risk_scores(cars: list[dict], effects: dict[str, float]) -> None:
    """Give every car a "risk" from 0 to 100, using only the columns that separate."""
    effects = usable_columns(cars, effects)
    total_effect = sum(abs(effect) for effect in effects.values())
    ranges = {
        column: (min(car[column] for car in cars), max(car[column] for car in cars))
        for column in effects
    }
    for car in cars:
        score = 0.0
        for column, effect in effects.items():
            low, high = ranges[column]
            position = (car[column] - low) / (high - low)
            if effect < 0:                  # a higher value would mean LOWER risk
                position = 1 - position
            score += abs(effect) / total_effect * position
        car["risk"] = score * 100


def main() -> None:
    """Compare the columns, score every car and print the ranking."""
    cars = load_cars()
    broke_count = sum(car["broke_down"] for car in cars)
    if broke_count < 2 or len(cars) - broke_count < 2:
        print("Need at least 2 cars that broke down and 2 that did not, to compare the groups.")
        return
    print(f"{len(cars)} cars, {broke_count} broke down\n")

    effects = compare_columns(cars)
    if not effects:
        print("\nNo column separates the groups, so no risk score can be built.")
        return
    effects = usable_columns(cars, effects)
    if not effects:
        print("\nNo usable features for scoring.")
        return
    total_effect = sum(abs(effect) for effect in effects.values())
    print("\nRisk score weights (used columns only):")
    for column, effect in effects.items():
        print(f"  {column:<17}{abs(effect) / total_effect:>5.0%}")

    add_risk_scores(cars, effects)
    ranked = sorted(cars, key=lambda car: car["risk"], reverse=True)

    print(f"\n{'rank':>4}  {'car':<9}{'risk':>6}{'km_since_svc':>14}{'km/day':>8}{'load':>7}  "
          f"{'80% rule':<9}broke down")
    for rank, car in enumerate(ranked, start=1):
        flagged = wear_percent(car["km_since_service"], SERVICE_INTERVAL_KM) >= WARN_AT_PERCENT
        print(
            f"{rank:>4}  {car['car_id']:<9}{car['risk']:>6.1f}{car['km_since_service']:>14,.0f}"
            f"{car['avg_daily_km']:>8.0f}{car['load_factor']:>7.2f}  "
            f"{'FLAGGED' if flagged else '-':<9}{'yes' if car['broke_down'] else 'no'}"
        )

    caught = sum(car["broke_down"] for car in ranked[:broke_count])
    print(f"\nCheck: {caught} of the {broke_count} cars that broke down are in the top {broke_count} by risk.")


if __name__ == "__main__":
    main()
