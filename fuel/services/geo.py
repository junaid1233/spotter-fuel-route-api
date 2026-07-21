import math

EARTH_RADIUS_MILES = 3958.7613


def haversine_miles(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance in miles."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    return 2 * EARTH_RADIUS_MILES * math.asin(min(1.0, math.sqrt(a)))


def point_to_segment_miles(
    plat: float, plng: float, lat1: float, lng1: float, lat2: float, lng2: float
) -> float:
    """Approximate distance from point to segment using equirectangular projection."""
    cos_lat = math.cos(math.radians((lat1 + lat2 + plat) / 3))
    x, y = plng * cos_lat, plat
    x1, y1 = lng1 * cos_lat, lat1
    x2, y2 = lng2 * cos_lat, lat2
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return haversine_miles(plat, plng, lat1, lng1)
    t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
    proj_x, proj_y = x1 + t * dx, y1 + t * dy
    proj_lng, proj_lat = proj_x / cos_lat, proj_y
    return haversine_miles(plat, plng, proj_lat, proj_lng)


def miles_to_lat_delta(miles: float) -> float:
    return miles / 69.0


def miles_to_lng_delta(miles: float, at_lat: float) -> float:
    return miles / (69.0 * max(0.1, math.cos(math.radians(at_lat))))
