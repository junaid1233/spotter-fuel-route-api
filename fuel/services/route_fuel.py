from __future__ import annotations

from dataclasses import dataclass

from django.conf import settings

from fuel.models import GeocodeStatus, TruckStop
from fuel.services.api_calls import ExternalApiCallCounter, reset_counter
from fuel.services.fuel_optimizer import (
    FuelPlanningError,
    plan_fuel_stops,
    total_fuel_cost,
)
from fuel.services.geocoding import GeoPoint, GeocodingError, geocode_us_location
from fuel.services.polyline import build_route_points
from fuel.services.routing import RoutingError, fetch_driving_route
from fuel.services.stop_matching import match_stops_to_route


@dataclass(frozen=True)
class RouteFuelResult:
    distance_miles: float
    mpg: float
    max_range_miles: float
    route_geojson: dict
    fuel_stops: list[dict]
    total_fuel_cost_usd: float
    external_api_calls: dict[str, int]
    start: dict
    finish: dict
    fuel_planning_warning: str | None = None
    corridor_stops_matched: int = 0


class RouteFuelService:
    def compute(
        self,
        *,
        start_text: str | None = None,
        finish_text: str | None = None,
        start_lat: float | None = None,
        start_lng: float | None = None,
        finish_lat: float | None = None,
        finish_lng: float | None = None,
    ) -> RouteFuelResult:
        counter: ExternalApiCallCounter = reset_counter()

        if start_lat is not None and start_lng is not None:
            start = GeoPoint(lat=start_lat, lng=start_lng, label=start_text or "start")
        elif start_text:
            start = geocode_us_location(start_text.strip())
        else:
            raise GeocodingError("Start location is required.")

        if finish_lat is not None and finish_lng is not None:
            finish = GeoPoint(
                lat=finish_lat, lng=finish_lng, label=finish_text or "finish"
            )
        elif finish_text:
            finish = geocode_us_location(finish_text.strip())
        else:
            raise GeocodingError("Finish location is required.")

        route = fetch_driving_route(start, finish)
        route_points = build_route_points(route.coordinates)

        bbox_stops = self._stops_in_expanded_bbox(route_points)
        candidates = match_stops_to_route(
            bbox_stops,
            route_points,
            corridor_miles=settings.FUEL_CORRIDOR_MILES,
        )

        fuel_warning: str | None = None
        try:
            plan = plan_fuel_stops(
                candidates,
                route.distance_miles,
                mpg=settings.FUEL_MPG,
                max_range_miles=settings.FUEL_MAX_RANGE_MILES,
            )
        except FuelPlanningError as exc:
            plan = []
            fuel_warning = (
                f"{exc} "
                f"({len(candidates)} stop(s) matched on route; "
                f"run `python manage.py geocode_stops` to load more prices.)"
            )

        fuel_stops_payload = [
            {
                "opis_id": s.opis_id,
                "name": s.name,
                "city": s.city,
                "state": s.state,
                "location": {"lat": s.lat, "lng": s.lng},
                "mile_marker": round(s.mile_marker, 2),
                "price_per_gallon": round(s.price_per_gallon, 3),
                "gallons": s.gallons,
                "cost_usd": s.cost_usd,
            }
            for s in plan
        ]

        return RouteFuelResult(
            distance_miles=round(route.distance_miles, 2),
            mpg=settings.FUEL_MPG,
            max_range_miles=settings.FUEL_MAX_RANGE_MILES,
            route_geojson={
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": route.coordinates,
                },
                "properties": {},
            },
            fuel_stops=fuel_stops_payload,
            total_fuel_cost_usd=total_fuel_cost(plan),
            external_api_calls=counter.as_dict(),
            start={"lat": start.lat, "lng": start.lng, "label": start.label},
            finish={"lat": finish.lat, "lng": finish.lng, "label": finish.label},
            fuel_planning_warning=fuel_warning,
            corridor_stops_matched=len(candidates),
        )

    def _stops_in_expanded_bbox(self, route_points) -> list[TruckStop]:
        from fuel.services.polyline import route_bounding_box

        min_lat, max_lat, min_lng, max_lng = route_bounding_box(
            route_points, settings.FUEL_CORRIDOR_MILES + 20
        )
        return list(
            TruckStop.objects.filter(
                geocode_status=GeocodeStatus.OK,
                lat__gte=min_lat,
                lat__lte=max_lat,
                lng__gte=min_lng,
                lng__lte=max_lng,
            ).only(
                "opis_id",
                "name",
                "city",
                "state",
                "min_retail_price",
                "lat",
                "lng",
            )
        )
