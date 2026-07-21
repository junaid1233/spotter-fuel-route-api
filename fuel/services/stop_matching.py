from __future__ import annotations

from fuel.models import TruckStop
from fuel.services.fuel_optimizer import FuelStopCandidate
from fuel.services.polyline import RoutePoint, project_mile_marker, route_bounding_box


def match_stops_to_route(
    stops: list[TruckStop],
    route: list[RoutePoint],
    *,
    corridor_miles: float,
) -> list[FuelStopCandidate]:
    if not route:
        return []

    min_lat, max_lat, min_lng, max_lng = route_bounding_box(route, corridor_miles)
    candidates: list[FuelStopCandidate] = []

    for stop in stops:
        if stop.lat is None or stop.lng is None:
            continue
        if not (min_lat <= stop.lat <= max_lat and min_lng <= stop.lng <= max_lng):
            continue
        mile, off_route = project_mile_marker(stop.lat, stop.lng, route)
        if off_route > corridor_miles:
            continue
        candidates.append(
            FuelStopCandidate(
                opis_id=stop.opis_id,
                name=stop.name,
                city=stop.city.strip(),
                state=stop.state,
                lat=stop.lat,
                lng=stop.lng,
                mile_marker=mile,
                price_per_gallon=float(stop.min_retail_price),
            )
        )

    # One entry per OPIS id — keep cheapest if duplicates at similar mile
    by_opis: dict[int, FuelStopCandidate] = {}
    for c in candidates:
        existing = by_opis.get(c.opis_id)
        if existing is None or c.price_per_gallon < existing.price_per_gallon:
            by_opis[c.opis_id] = c
    return list(by_opis.values())
