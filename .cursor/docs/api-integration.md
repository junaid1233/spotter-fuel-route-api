# API Integration Reference

## Public endpoints

| Method | Path | View | Purpose |
|---|---|---|---|
| GET | `/` | `ApiIndexView` | Endpoint discovery |
| GET | `/demo/` | `DemoMapView` | Leaflet planner |
| GET | `/api/v1/health/` | `HealthView` | Health response |
| GET, POST | `/api/v1/route/` | `RouteView` | Route and fuel plan |

## Request chain

```text
Client
  → config.urls / fuel.urls
  → RouteView.get|post
  → RouteRequestSerializer
  → RouteFuelService.compute
      → geocode_us_location (only without complete coordinates)
      → fetch_driving_route
          → OpenRouteService
          → OSRM only when ORS returns 401/403
      → local ORM and algorithms
  → RouteFuelResult
  → DRF JSON Response
```

## Route input forms

### Names

```json
{"start": "Chicago, IL", "finish": "Denver, CO"}
```

### Coordinates

```json
{
  "start_lat": 41.8781,
  "start_lng": -87.6298,
  "finish_lat": 39.7392,
  "finish_lng": -104.9903
}
```

Each endpoint may use a name or complete coordinate pair. Complete coordinates take precedence; supplied names remain labels.

## Adding an endpoint

### 1. URL

Use the existing `fuel/urls.py` pattern:

```python
urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("route/", RouteView.as_view(), name="route"),
]
```

Use `config/urls.py` only for root-level mounting.

### 2. Serializer

Define non-model inputs in `fuel/serializers.py`:

```python
class RouteRequestSerializer(serializers.Serializer):
    start = serializers.CharField(required=False, allow_blank=False)
    start_lat = serializers.FloatField(required=False)
    start_lng = serializers.FloatField(required=False)
```

Put paired/alternative-field validation in `validate()`.

### 3. View

Follow the current DRF flow:

```python
serializer = RouteRequestSerializer(data=request.data)
serializer.is_valid(raise_exception=True)
return self._build_route_response(serializer.validated_data)
```

Keep GET conversion and POST validation semantically equivalent. Convert parsing failures into serializer errors.

### 4. Service

Add multi-step behavior under `fuel/services/`; do not place provider calls or ORM algorithms in the view.

### 5. Error mapping

| Service result/failure | HTTP behavior |
|---|---|
| Serializer validation | 400 |
| `LocationNotInUSAError` | 400 |
| `GeocodingError` | 400 |
| `RoutingError` | 502 |
| `FuelPlanningError` | 200 with `fuel_planning_warning` |

### 6. Contract updates

Update:

- `fuel/tests.py` or future `fuel/tests/`
- `README.md`
- `postman/Spotter-Fuel-Route.postman_collection.json`
- Demo JavaScript when response fields change

## Provider patterns

### GET with query parameters

```python
params = {
    "text": text,
    "boundary.country": "US",
    "size": 1,
}
response = client.get(url, params=params, headers=_ors_headers())
```

### POST with JSON body

```python
body = {
    "coordinates": [
        [start.lng, start.lat],
        [finish.lng, finish.lat],
    ]
}
response = client.post(url, json=body, headers={"Authorization": settings.ORS_API_KEY})
```

Always use `settings.HTTP_TIMEOUT_SECONDS`. Never read `.env` directly outside settings.

## Deserialization

| Shape | Existing pattern |
|---|---|
| Object | `geometry = route.get("geometry") or {}` |
| List under key | `features = data.get("features") or []` |
| Another list under key | `routes = data.get("routes") or []` |
| Primitive | `float(route.get("distance") or 0)` |
| Required nested list | Validate length before indexing |

Provider modules must reject absent or malformed route geometry through typed exceptions.

## Coordinate contract

| Boundary | Order |
|---|---|
| ORS/OSRM/GeoJSON | `[lng, lat]` |
| `GeoPoint` | Named `lat`, `lng` fields |
| Leaflet | `[lat, lng]` |

Never infer order from numeric range; convert explicitly at the boundary.

## External-call accounting

`RouteFuelService.compute()` calls `reset_counter()` at request start. Provider functions increment `get_counter().geocode` or `.route` after an attempted request.

ORS authorization fallback can produce two route calls: one failed ORS call plus one OSRM call. The counter is module-global and not safe for concurrent requests; treat this as known debt.

## Current contract risks

- `_query_to_payload()` converts GET coordinate strings with `float()` before serializer handling; malformed values can become a 500.
- Coordinate inputs are not explicitly range-validated or restricted to the USA.
- API views intentionally have no authentication or permissions.
- HTTPX transport exceptions are not consistently wrapped.
- The OSRM fallback is a public demo service and has no production SLA.
