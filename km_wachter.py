# km_wachter.py
# KM-Waechter decides when a Vossberg Mobility car needs a service.
# Written in 2013. Nobody has cleaned it up since.

SERVICE_INTERVAL_KM = 15000
WARN_AT_PERCENT = 80


def wear_percent(km_since_service: float, interval: float) -> float:
    """Return how much of the service interval is used up, as a percentage."""
    return km_since_service / interval * 100


def km_since_service(car: dict) -> float | None:
    """Return km driven since the last service, or None if there is no reading."""
    last = car.get("last_service_km")
    if last is None:
        return None
    return car["odometer"] - last


def needs_service(car: dict) -> bool:
    """Return True if the car has used up at least WARN_AT_PERCENT of its interval."""
    km_since = km_since_service(car)
    if km_since is None:
        return False
    return wear_percent(km_since, SERVICE_INTERVAL_KM) >= WARN_AT_PERCENT


def check_fleet(fleet: list[dict]) -> list[str]:
    """Print and return the ids of all cars that need a service."""
    flagged = []
    for car in fleet:
        if needs_service(car):
            flagged.append(car["id"])
            print(f"SERVICE DUE: {car['id']}")
    return flagged
