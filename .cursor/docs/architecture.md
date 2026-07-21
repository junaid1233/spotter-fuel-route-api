# Architecture Reference

## System shape

Single-process Django 5.1 / DRF 3.15 application with one domain app, synchronous provider calls, SQLite persistence, and a framework-free Leaflet demo.

```text
Browser / API client
        │
        ▼
config/urls.py → fuel/urls.py
        │
        ▼
RouteView ── RouteRequestSerializer
        │
        ▼
RouteFuelService.compute
   ├── GeoPoint from coordinates or geocode_us_location
   ├── fetch_driving_route (ORS → OSRM on 401/403)
   ├── build_route_points
   ├── TruckStop bounding-box ORM query
   ├── match_stops_to_route
   └── plan_fuel_stops
        │
        ▼
RouteFuelResult → DRF Response → Leaflet/JSON client
```

## Layer boundaries

| Layer | Files | Responsibility | Must not |
|---|---|---|---|
| Configuration | `config/settings.py`, `config/urls.py` | Environment, Django setup, root routing | Calculate routes |
| HTTP | `fuel/views.py`, `fuel/urls.py` | Input flow, status mapping, response contract | Call providers directly |
| Validation | `fuel/serializers.py` | Cross-field route input validation | Query models |
| Orchestration | `fuel/services/route_fuel.py` | Coordinate/provider/ORM/algorithm sequence | Import DRF |
| Providers | `geocoding.py`, `routing.py` | HTTP requests and provider DTOs/errors | Return DRF responses |
| Domain algorithms | `geo.py`, `polyline.py`, `fuel_optimizer.py` | Deterministic calculations | Perform HTTP or writes |
| Matching | `stop_matching.py` | Convert `TruckStop` rows into route candidates | Mutate rows |
| Persistence | `models.py`, migrations | Truck-stop schema and geocode state | Own API behavior |
| Data jobs | management commands | Import and geocode lifecycle | Run during requests |
| Demo | `templates/fuel/demo_map.html` | Same-origin API client and Leaflet rendering | Embed secrets |

## Dependency direction

```text
config.urls
  └── fuel.views
        ├── fuel.serializers
        ├── fuel.services.route_fuel
        └── service exception types

fuel.services.route_fuel
  ├── fuel.models
  ├── geocoding / routing
  ├── polyline / stop_matching
  └── fuel_optimizer
```

✅ Existing view import:

```python
from fuel.serializers import RouteRequestSerializer
from fuel.services.route_fuel import RouteFuelService
```

❌ Do not reverse the dependency:

```python
# Forbidden inside fuel/services/*
from fuel.views import RouteView
from rest_framework.response import Response
```

## Wiring and dependency access

There is no DI container or repository abstraction.

| Dependency | Construction/access |
|---|---|
| Route use case | `service = RouteFuelService()` inside `RouteView` |
| Runtime config | `from django.conf import settings` |
| HTTP client | `httpx.Client(...)` inside provider function |
| Database | `TruckStop.objects` directly in orchestrator/commands |
| Request call count | `reset_counter()` then `get_counter()` |

Tests patch the imported consumer seam, not the provider definition:

```python
@patch("fuel.services.route_fuel.fetch_driving_route")
@patch("fuel.services.route_fuel.geocode_us_location")
```

`fuel/services/api_calls.py` uses module-global mutable state. It is not request-safe under concurrency; do not copy that pattern.

## Directory map

```text
config/                         # Django project settings/entrypoints
fuel/
├── management/commands/        # import_fuel_prices, geocode_stops
├── migrations/                 # generated database history
├── services/                   # use case, providers, route algorithms
├── templates/fuel/             # product-style Leaflet demo
├── models.py                   # TruckStop and GeocodeStatus
├── serializers.py              # route request alternatives
├── views.py                    # API index, health, route, demo
├── urls.py                     # /health/ and /route/
└── tests.py                    # current seven-test suite
postman/                        # importable API collection
fuel-prices-for-be-assessment.csv
```

## New endpoint checklist

1. Add the path to `fuel/urls.py`.
2. Add or extend a serializer in `fuel/serializers.py`.
3. Add a thin `APIView` in `fuel/views.py`.
4. Put multi-step behavior in `fuel/services/`.
5. Put provider HTTP behind a typed service exception.
6. Map service exceptions to explicit HTTP statuses.
7. Add a `SimpleTestCase` or `TestCase` regression test.
8. Update README endpoint examples and the Postman collection.

## Invariants

- API route coordinates are `[longitude, latitude]`.
- Leaflet coordinates are `[latitude, longitude]`.
- Complete coordinate pairs take precedence over location text.
- Fuel planning starts with a full tank.
- Planning failure returns route data plus `fuel_planning_warning`.
- Only `GeocodeStatus.OK` stops enter route matching.
- Fuel prices remain static until the CSV is reimported.
