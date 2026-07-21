from __future__ import annotations

from dataclasses import dataclass

import httpx
from django.conf import settings

from fuel.services.api_calls import get_counter
from fuel.services.geocoding import GeoPoint


class RoutingError(Exception):
    pass


@dataclass(frozen=True)
class RouteResult:
    coordinates: list[list[float]]
    distance_miles: float


def _fetch_osrm_route(start: GeoPoint, finish: GeoPoint) -> RouteResult:
    """Use the public OSRM service when the configured ORS key is unauthorized."""
    coordinates = f"{start.lng},{start.lat};{finish.lng},{finish.lat}"
    url = f"https://router.project-osrm.org/route/v1/driving/{coordinates}"
    params = {"overview": "full", "geometries": "geojson"}

    with httpx.Client(timeout=settings.HTTP_TIMEOUT_SECONDS) as client:
        response = client.get(url, params=params)
        get_counter().route += 1

    if response.status_code != 200:
        raise RoutingError(
            f"Fallback routing failed ({response.status_code}): {response.text[:300]}"
        )

    data = response.json()
    routes = data.get("routes") or []
    if data.get("code") != "Ok" or not routes:
        raise RoutingError("Fallback routing returned no routes.")

    route = routes[0]
    geometry = route.get("geometry") or {}
    coords = geometry.get("coordinates") or []
    if len(coords) < 2:
        raise RoutingError("Fallback route geometry is too short.")

    return RouteResult(
        coordinates=coords,
        distance_miles=float(route.get("distance") or 0) / 1609.344,
    )


def fetch_driving_route(start: GeoPoint, finish: GeoPoint) -> RouteResult:
    if not settings.ORS_API_KEY:
        raise RoutingError("ORS_API_KEY is not configured.")

    url = f"{settings.ORS_BASE_URL}/v2/directions/driving-car/geojson"
    body = {
        "coordinates": [
            [start.lng, start.lat],
            [finish.lng, finish.lat],
        ]
    }
    with httpx.Client(timeout=settings.HTTP_TIMEOUT_SECONDS) as client:
        response = client.post(url, json=body, headers={"Authorization": settings.ORS_API_KEY})
        get_counter().route += 1
        if response.status_code in (401, 403):
            return _fetch_osrm_route(start, finish)
        if response.status_code != 200:
            raise RoutingError(
                f"Routing failed ({response.status_code}): {response.text[:300]}"
            )
        data = response.json()

    features = data.get("features") or []
    if not features:
        raise RoutingError("Routing returned no features.")

    geometry = features[0].get("geometry") or {}
    coords = geometry.get("coordinates") or []
    if len(coords) < 2:
        raise RoutingError("Route geometry is too short.")

    summary = (features[0].get("properties") or {}).get("summary") or {}
    distance_m = float(summary.get("distance") or 0)
    distance_miles = distance_m / 1609.344

    return RouteResult(coordinates=coords, distance_miles=distance_miles)
