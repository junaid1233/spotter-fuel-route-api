from __future__ import annotations

from dataclasses import dataclass

from fuel.services.geo import haversine_miles, point_to_segment_miles


@dataclass(frozen=True)
class RoutePoint:
    lat: float
    lng: float
    mile: float


def build_route_points(coordinates: list[list[float]]) -> list[RoutePoint]:
    """Build cumulative mile markers from GeoJSON [lng, lat] coordinates."""
    if not coordinates:
        return []
    points: list[RoutePoint] = []
    cumulative = 0.0
    lng0, lat0 = coordinates[0][0], coordinates[0][1]
    points.append(RoutePoint(lat=lat0, lng=lng0, mile=0.0))
    for lng, lat in coordinates[1:]:
        cumulative += haversine_miles(lat0, lng0, lat, lng)
        points.append(RoutePoint(lat=lat, lng=lng, mile=cumulative))
        lat0, lng0 = lat, lng
    return points


def project_mile_marker(
    plat: float, plng: float, route: list[RoutePoint]
) -> tuple[float, float]:
    """
    Return (mile_marker along route, distance off route in miles).
    """
    if len(route) < 2:
        if route:
            return 0.0, haversine_miles(plat, plng, route[0].lat, route[0].lng)
        return 0.0, float("inf")

    best_dist = float("inf")
    best_mile = 0.0
    for i in range(len(route) - 1):
        a, b = route[i], route[i + 1]
        dist = point_to_segment_miles(plat, plng, a.lat, a.lng, b.lat, b.lng)
        if dist < best_dist:
            best_dist = dist
            seg_len = haversine_miles(a.lat, a.lng, b.lat, b.lng)
            if seg_len == 0:
                best_mile = a.mile
            else:
                along = haversine_miles(a.lat, a.lng, plat, plng)
                along = min(along, seg_len)
                best_mile = a.mile + along
    return best_mile, best_dist


def route_bounding_box(
    route: list[RoutePoint], corridor_miles: float
) -> tuple[float, float, float, float]:
    """Return (min_lat, max_lat, min_lng, max_lng) expanded by corridor."""
    lats = [p.lat for p in route]
    lngs = [p.lng for p in route]
    min_lat, max_lat = min(lats), max(lats)
    min_lng, max_lng = min(lngs), max(lngs)
    mid_lat = (min_lat + max_lat) / 2
    from fuel.services.geo import miles_to_lat_delta, miles_to_lng_delta

    dlat = miles_to_lat_delta(corridor_miles)
    dlng = miles_to_lng_delta(corridor_miles, mid_lat)
    return min_lat - dlat, max_lat + dlat, min_lng - dlng, max_lng + dlng
