from __future__ import annotations

from dataclasses import dataclass


class FuelPlanningError(Exception):
    pass


class NoStopsInRangeError(FuelPlanningError):
    pass


@dataclass(frozen=True)
class FuelStopCandidate:
    opis_id: int
    name: str
    city: str
    state: str
    lat: float
    lng: float
    mile_marker: float
    price_per_gallon: float


@dataclass(frozen=True)
class PlannedFuelStop:
    opis_id: int
    name: str
    city: str
    state: str
    lat: float
    lng: float
    mile_marker: float
    price_per_gallon: float
    gallons: float
    cost_usd: float


def plan_fuel_stops(
    candidates: list[FuelStopCandidate],
    total_miles: float,
    *,
    mpg: float,
    max_range_miles: float,
) -> list[PlannedFuelStop]:
    """
    Minimum-cost refueling along a route with partial fills allowed.
    Starts with a full tank (range = max_range_miles).
    """
    if total_miles <= max_range_miles:
        return []

    tank_gallons = max_range_miles / mpg
    stops = sorted(
        [s for s in candidates if 0 < s.mile_marker < total_miles],
        key=lambda s: s.mile_marker,
    )
    if not stops:
        raise NoStopsInRangeError("No fuel stops found along the route within corridor.")

    pos = 0.0
    fuel = tank_gallons
    plan: list[PlannedFuelStop] = []

    while pos < total_miles - 1e-6:
        reach = pos + fuel * mpg
        if reach >= total_miles - 1e-6:
            break

        window = [s for s in stops if pos < s.mile_marker <= reach + 1e-6]
        if not window:
            raise NoStopsInRangeError(
                f"No fuel stop reachable between mile {pos:.1f} and {reach:.1f}."
            )

        cheapest = min(window, key=lambda s: s.price_per_gallon)
        miles_to_stop = cheapest.mile_marker - pos
        fuel -= miles_to_stop / mpg
        if fuel < -1e-6:
            raise NoStopsInRangeError("Insufficient fuel to reach selected stop.")
        pos = cheapest.mile_marker

        next_reach = pos + tank_gallons * mpg
        if next_reach >= total_miles - 1e-6:
            gallons_needed = max(0.0, (total_miles - pos) / mpg - fuel)
            gallons_needed = min(gallons_needed, tank_gallons - fuel)
            if gallons_needed > 1e-6:
                cost = gallons_needed * cheapest.price_per_gallon
                plan.append(
                    PlannedFuelStop(
                        opis_id=cheapest.opis_id,
                        name=cheapest.name,
                        city=cheapest.city,
                        state=cheapest.state,
                        lat=cheapest.lat,
                        lng=cheapest.lng,
                        mile_marker=cheapest.mile_marker,
                        price_per_gallon=cheapest.price_per_gallon,
                        gallons=round(gallons_needed, 3),
                        cost_usd=round(cost, 2),
                    )
                )
                fuel += gallons_needed
            break

        future = [s for s in stops if pos < s.mile_marker <= next_reach + 1e-6]
        if not future:
            raise NoStopsInRangeError("No fuel stop reachable after refueling.")

        next_cheapest = min(future, key=lambda s: s.price_per_gallon)
        if cheapest.price_per_gallon <= next_cheapest.price_per_gallon:
            gallons_to_buy = tank_gallons - fuel
        else:
            miles_to_next = next_cheapest.mile_marker - pos
            gallons_to_next = miles_to_next / mpg
            gallons_to_buy = max(0.0, gallons_to_next - fuel)

        gallons_to_buy = min(gallons_to_buy, tank_gallons - fuel)
        if gallons_to_buy <= 1e-6:
            gallons_to_buy = min(tank_gallons - fuel, tank_gallons * 0.05)
            if gallons_to_buy <= 1e-6:
                gallons_to_buy = tank_gallons - fuel

        cost = gallons_to_buy * cheapest.price_per_gallon
        plan.append(
            PlannedFuelStop(
                opis_id=cheapest.opis_id,
                name=cheapest.name,
                city=cheapest.city,
                state=cheapest.state,
                lat=cheapest.lat,
                lng=cheapest.lng,
                mile_marker=cheapest.mile_marker,
                price_per_gallon=cheapest.price_per_gallon,
                gallons=round(gallons_to_buy, 3),
                cost_usd=round(cost, 2),
            )
        )
        fuel += gallons_to_buy

    return plan


def total_fuel_cost(plan: list[PlannedFuelStop]) -> float:
    return round(sum(s.cost_usd for s in plan), 2)
