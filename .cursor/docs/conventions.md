# Conventions Reference

## Naming

| Thing | File naming | Symbol naming | Repository example |
|---|---|---|---|
| Service module | `snake_case.py` | Functions `snake_case` | `route_fuel.py`, `plan_fuel_stops` |
| Django model | `models.py` | `PascalCase` | `TruckStop` |
| Serializer | `serializers.py` | `<UseCase>Serializer` | `RouteRequestSerializer` |
| View | `views.py` | `<Purpose>View` | `RouteView`, `HealthView` |
| DTO/value object | Domain module | `PascalCase` | `GeoPoint`, `RouteResult` |
| Service exception | Provider/domain module | `<Concern>Error` | `RoutingError` |
| Private helper | Same concern module | Leading `_` | `_fetch_osrm_route` |
| Setting/constant | Settings/domain module | `UPPER_SNAKE_CASE` | `FUEL_MPG` |
| Management command | `snake_case.py` | `Command` | `geocode_stops.py` |
| Test method | `tests.py` | `test_<behavior>` | `test_unreachable_raises` |
| URL name | URL module | Kebab case | `api-index`, `demo-map` |

## Imports

Order:

1. `from __future__ import annotations`
2. Standard library
3. Django and third-party packages
4. Absolute project imports beginning with `fuel.`

✅

```python
from dataclasses import dataclass

import httpx
from django.conf import settings

from fuel.services.api_calls import get_counter
from fuel.services.geocoding import GeoPoint
```

❌

```python
from .geocoding import *
```

There are no barrel modules. Existing `__init__.py` files do not re-export symbols; import from the defining module.

## Immutable service values

Use frozen dataclasses for values crossing service boundaries:

```python
@dataclass(frozen=True)
class RouteResult:
    coordinates: list[list[float]]
    distance_miles: float
```

Current inventory:

| Module | Values |
|---|---|
| `geocoding.py` | `GeoPoint` |
| `routing.py` | `RouteResult` |
| `polyline.py` | `RoutePoint` |
| `fuel_optimizer.py` | `FuelStopCandidate`, `PlannedFuelStop` |
| `route_fuel.py` | `RouteFuelResult` |
| `api_calls.py` | `ExternalApiCallCounter` |

Do not mutate frozen values. Construct a replacement value when data changes.

## Django patterns

### Text choices

```python
class GeocodeStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    OK = "ok", "OK"
    FAILED = "failed", "Failed"
```

Use `GeocodeStatus.OK`; do not duplicate the raw string.

### Non-model request validation

```python
class RouteRequestSerializer(serializers.Serializer):
    start = serializers.CharField(required=False, allow_blank=False)
    start_lat = serializers.FloatField(required=False)
    start_lng = serializers.FloatField(required=False)
```

Keep coordinate-pair rules in `validate()`, not in `RouteView`.

### Thin API view

```python
def post(self, request):
    serializer = RouteRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return self._build_route_response(serializer.validated_data)
```

The view owns status mapping; `RouteFuelService` owns the operation.

## Errors

| Error | Raised by | HTTP mapping |
|---|---|---:|
| `LocationNotInUSAError` | Geocoder | 400 |
| `GeocodingError` | Geocoder/input resolution | 400 |
| `RoutingError` | Route provider | 502 |
| `FuelPlanningError` | Optimizer | Warning in 200 response |

Provider modules must translate provider/shape failures into their typed error.

## Configuration

- Define environment-backed values in `config/settings.py`.
- Add safe placeholders/defaults to `.env.example`.
- Document the variable in README.
- Never print, cite, or commit `.env`.
- Use `HTTP_TIMEOUT_SECONDS` for provider calls.

## UI conventions

- The demo remains vanilla HTML/CSS/JavaScript with Leaflet.
- Escape API/provider strings using `escapeHtml()` before `innerHTML`.
- Maintain loading, success, and error states through `setStatus()`.
- Reverse API coordinates only at the Leaflet boundary:

```javascript
data.route.geometry.coordinates.map(([lng, lat]) => [lat, lng])
```

## Tooling boundaries

No Black, Ruff, isort, mypy, pytest, or coverage configuration exists. Do not claim those styles or commands are enforced. Generated migrations are exempt from handwritten quote/import conventions.
