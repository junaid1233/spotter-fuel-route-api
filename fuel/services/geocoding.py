from __future__ import annotations

from dataclasses import dataclass

import httpx
from django.conf import settings

from fuel.services.api_calls import get_counter


class GeocodingError(Exception):
    pass


class LocationNotInUSAError(GeocodingError):
    pass


@dataclass(frozen=True)
class GeoPoint:
    lat: float
    lng: float
    label: str


def _ors_headers() -> dict[str, str]:
    return {"Authorization": settings.ORS_API_KEY}


def geocode_us_location(text: str) -> GeoPoint:
    if not settings.ORS_API_KEY:
        raise GeocodingError("ORS_API_KEY is not configured.")

    params = {
        "text": text,
        "boundary.country": "US",
        "size": 1,
    }
    url = f"{settings.ORS_BASE_URL}/geocode/search"
    with httpx.Client(timeout=settings.HTTP_TIMEOUT_SECONDS) as client:
        response = client.get(url, params=params, headers=_ors_headers())
        get_counter().geocode += 1
        if response.status_code != 200:
            raise GeocodingError(
                f"Geocoding failed ({response.status_code}): {response.text[:200]}"
            )
        data = response.json()

    features = data.get("features") or []
    if not features:
        raise GeocodingError(f"Could not geocode location: {text!r}")

    props = features[0].get("properties") or {}
    country = (props.get("country_a") or props.get("country_code") or "").upper()
    if country and country not in ("US", "USA"):
        raise LocationNotInUSAError(f"Location is not in the USA: {text!r}")

    coords = features[0]["geometry"]["coordinates"]
    lng, lat = float(coords[0]), float(coords[1])
    label = props.get("label") or text
    return GeoPoint(lat=lat, lng=lng, label=label)


def geocode_stop_address(city: str, state: str, address: str = "") -> GeoPoint | None:
    """Geocode a truck stop for batch import (same ORS API)."""
    parts = [p for p in (address.strip(), city.strip(), state.strip(), "USA") if p]
    query = ", ".join(parts)
    try:
        return geocode_us_location(query)
    except GeocodingError:
        return None
