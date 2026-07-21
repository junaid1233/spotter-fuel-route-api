# Testing Reference

## Current suite

| Test class | Base | Scope | Location |
|---|---|---|---|
| `FuelOptimizerTests` | `SimpleTestCase` | Refueling algorithm | `fuel/tests.py` |
| `PolylineTests` | `SimpleTestCase` | Route geometry | `fuel/tests.py` |
| `RouteApiTests` | `TestCase` | ORM plus API response | `fuel/tests.py` |

Use `SimpleTestCase` when no database is required. Use `TestCase` for ORM isolation or Django's `self.client`.

## Commands

```powershell
# Entire app
python manage.py test fuel

# One test class
python manage.py test fuel.tests.RouteApiTests

# One test
python manage.py test fuel.tests.RouteApiTests.test_route_endpoint_returns_geojson
```

No coverage package or threshold is configured. There is no valid coverage command until tooling is added.

## Pure unit-test template

Adapted from `FuelOptimizerTests`:

```python
from django.test import SimpleTestCase

from fuel.services.fuel_optimizer import (
    FuelStopCandidate,
    plan_fuel_stops,
)


class FuelOptimizerTests(SimpleTestCase):
    def test_long_trip_picks_cheaper_stop(self):
        candidates = [
            FuelStopCandidate(1, "A", "X", "IL", 41.0, -87.0, 200, 3.9),
            FuelStopCandidate(2, "B", "Y", "IL", 41.1, -88.0, 250, 2.9),
        ]

        plan = plan_fuel_stops(candidates, 900, mpg=10, max_range_miles=500)

        self.assertIn(2.9, [stop.price_per_gallon for stop in plan])
```

Keep values small and deterministic. Test externally visible behavior rather than helper implementation.

## API/ORM template

Adapted from `RouteApiTests`:

```python
from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase

from fuel.models import GeocodeStatus, TruckStop


class RouteApiTests(TestCase):
    def setUp(self):
        TruckStop.objects.create(
            opis_id=999,
            name="Test Stop",
            address="I-80",
            city="La Salle",
            state="IL",
            min_retail_price=Decimal("2.999"),
            lat=41.333,
            lng=-89.091,
            geocode_status=GeocodeStatus.OK,
        )

    @patch("fuel.services.route_fuel.fetch_driving_route")
    @patch("fuel.services.route_fuel.geocode_us_location")
    def test_route_endpoint_returns_geojson(self, mock_geocode, mock_route):
        response = self.client.post(
            "/api/v1/route/",
            data={"start": "Chicago, IL", "finish": "Denver, CO"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
```

Supply the real `GeoPoint` and `RouteResult` mock values before issuing the request.

## Mock rules

Patch where the symbol is consumed:

| Unit under test | Correct patch |
|---|---|
| `RouteFuelService.compute` geocoding | `fuel.services.route_fuel.geocode_us_location` |
| `RouteFuelService.compute` routing | `fuel.services.route_fuel.fetch_driving_route` |
| Direct provider HTTP test | Patch `httpx.Client` in that provider module |

✅

```python
mock_geocode.side_effect = [
    GeoPoint(41.8781, -87.6298, "Chicago, IL"),
    GeoPoint(39.7392, -104.9903, "Denver, CO"),
]
```

❌ Do not call ORS or OSRM from automated tests.

## Test data

- No fixtures, factories, or seed framework exists.
- Construct dataclasses inline for pure tests.
- Create `TruckStop` rows in `setUp()` for database tests.
- Use `Decimal` for `min_retail_price`.
- Use `GeocodeStatus` enum values, not raw strings.
- Never load the full tracked CSV for ordinary unit tests.

## Test placement

Keep `fuel/tests.py` while the suite is small. When splitting:

```text
fuel/tests/
├── __init__.py
├── test_api.py
├── test_fuel_optimizer.py
├── test_polyline.py
├── test_providers.py
└── test_commands.py
```

Do not keep both `fuel/tests.py` and `fuel/tests/` because Python module/package naming would conflict.

## Coverage expectations by change

| Changed area | Required regression |
|---|---|
| Serializer/view | Valid request, invalid request, status mapping |
| Optimizer | Reachable, unreachable, price ordering, rounding |
| Geometry/matching | Deterministic coordinate and corridor cases |
| Routing/geocoding | Success shape, provider error, malformed payload |
| ORS fallback | 401/403 fallback and fallback failure |
| Management command | Idempotency, retry/limit behavior |
| Model | Migration plus query behavior |

## Known gaps

- Invalid GET floats and partial coordinate pairs
- Provider HTTP behavior and transport failures
- OSRM fallback
- Stop matching/bounding-box filtering
- Both management commands
- Warning response paths
- Browser demo behavior
