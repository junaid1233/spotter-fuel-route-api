# Code Structure Reference

## Thresholds

| Rule | Warn | Hard limit | Exemptions |
|---|---:|---:|---|
| Source file length | >300 lines | >500 lines | Generated migrations, CSV, config/data |
| Function/method length | >40 lines | >75 lines | None |
| Class length | >200 lines | — | Generated code |
| Nesting inside a function | >3 levels | — | None |
| Parameters per function | >4 | Group into an object/dataclass | Framework-required signatures |

Single responsibility: one module must expose one cohesive concern. A module that performs HTTP, persistence mutation, and response formatting must be split.

Apply these checks to every file created or materially changed in a task. Fix clear extractions before completion; report design-level violations with exact locations.

## Python 3.10+ rules

| Rule | Required pattern |
|---|---|
| Public signatures | Add parameter and return type hints |
| Imports | Never use wildcard imports |
| Functions | Extract cohesive helpers above 40 lines |
| Constructors | Keep `__init__` at 15 lines or fewer |
| Modules | One caller-facing concern |
| Immutable DTOs | Use `@dataclass(frozen=True)` |
| Pure algorithms | No Django, HTTP, ORM writes, or mutable globals |

✅ Typed immutable boundary:

```python
@dataclass(frozen=True)
class GeoPoint:
    lat: float
    lng: float
    label: str
```

❌ Untyped mutable transfer objects:

```python
def resolve_location(value):
    return {"lat": value[0], "lng": value[1]}
```

## Django-specific structure

- Views: validate, map errors/statuses, serialize output.
- Serializers: own input and cross-field validation.
- `RouteFuelService`: orchestrate the use case.
- Provider modules: own external HTTP and typed failures.
- Geometry and optimizer modules: remain deterministic.
- Management commands: remain resumable and idempotent.
- Model changes: generate and review migrations.
- Tests: `SimpleTestCase` without ORM, `TestCase` with ORM/API.

✅ Thin view:

```python
def post(self, request):
    serializer = RouteRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return self._build_route_response(serializer.validated_data)
```

❌ A view containing `httpx` calls, `TruckStop.objects` queries, or fuel-selection loops.

## Current baseline

### Hard-limit violations

| Location | Approximate size | Required direction |
|---|---:|---|
| `fuel/templates/fuel/demo_map.html` | 765 lines | Extract static CSS and JavaScript before substantial additions |
| `fuel_optimizer.plan_fuel_stops` | 103 lines | Extract reachability, purchase, and stop-selection helpers |
| `RouteFuelService.compute` | 89 lines | Extract endpoint resolution and payload construction |
| Demo JavaScript `run()` | 78 lines | Extract fetch, map rendering, and request-state helpers |

### Warning-level violations

| Location | Approximate size | Suggested extraction |
|---|---:|---|
| `import_fuel_prices.Command.handle` | 46 lines | Separate CSV aggregation from database persistence |

`README.md` is over 300 lines but is documentation, not source. `fuel-prices-for-be-assessment.csv` is source data and exempt.

Do not perform unrelated refactors solely to satisfy the baseline. Do not make any violation larger. When materially editing one, reduce or eliminate it.

## Completion procedure

1. List every created or modified source file.
2. Count lines and identify the longest changed function/class.
3. Check nesting depth and parameter count.
4. Check that each file has one primary concern.
5. Apply the Python and Django rules above.
6. Fix straightforward violations.
7. Report unresolved violations with file, symbol/line range, and recommended split.

## Practical split targets

### Demo template

```text
fuel/templates/fuel/demo_map.html
fuel/static/fuel/demo_map.css
fuel/static/fuel/demo_map.js
```

Keep Django HTML structure in the template, product styling in CSS, and city/map/request behavior in JavaScript.

### Optimizer

Potential private helpers in `fuel_optimizer.py`:

```text
_reachable_stops(...)
_gallons_for_next_leg(...)
_planned_stop(...)
```

Preserve existing `FuelStopCandidate`, `PlannedFuelStop`, and exception contracts while extracting.
