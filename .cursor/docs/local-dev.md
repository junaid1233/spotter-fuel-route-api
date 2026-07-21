# Local Development Reference

## Prerequisites

| Requirement | Version/source |
|---|---|
| Python | 3.10+ |
| Django | `>=5.1,<5.2` |
| Django REST Framework | `>=3.15,<4` |
| HTTPX | `>=0.27,<1` |
| OpenRouteService key | Required for geocoding and primary routing |
| Database | SQLite, bundled with Python |

Dependencies use compatible ranges in `requirements.txt`; no lockfile exists.

## First-time setup

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py import_fuel_prices
python manage.py geocode_stops --limit 100
python manage.py runserver
```

Add a valid key to `.env`:

```env
ORS_API_KEY=your_key_here
```

Never commit, print, or include the real `.env` in documentation.

## URLs

| Purpose | URL |
|---|---|
| API index | `http://127.0.0.1:8000/` |
| Product demo | `http://127.0.0.1:8000/demo/` |
| Health | `http://127.0.0.1:8000/api/v1/health/` |
| Route API | `http://127.0.0.1:8000/api/v1/route/` |
| Admin | `http://127.0.0.1:8000/admin/` |

## Database lifecycle

### Schema

```powershell
python manage.py makemigrations fuel
python manage.py migrate
```

Review generated migrations. Do not hand-edit routine migration output.

### Fuel prices

```powershell
python manage.py import_fuel_prices
python manage.py import_fuel_prices --csv path\to\prices.csv
```

The importer keeps the lowest retail price per OPIS ID and preserves existing geocoding fields.

### Stop geocoding

```powershell
python manage.py geocode_stops --limit 100
python manage.py geocode_stops --sleep 1.5
python manage.py geocode_stops --retry-failed
```

The command is resumable:

- Default selection: `GeocodeStatus.PENDING`
- `--retry-failed`: also select `FAILED`
- Success: set coordinates, `OK`, and `geocoded_at`
- Failure: set `FAILED`

Do not run full geocoding without explicit user approval. Roughly 8,000 stops at about one request per second can take more than two hours and consume provider quota.

## Tests

```powershell
python manage.py test fuel
```

Tests mock route/geocode boundaries and must not require a real provider key.

## Environment variables

| Variable | Default | Notes |
|---|---|---|
| `ORS_API_KEY` | Empty | Required by current routing entrypoint |
| `ORS_BASE_URL` | `https://api.openrouteservice.org` | Primary provider |
| `FUEL_MPG` | `10` | Converted to float at settings import |
| `FUEL_MAX_RANGE_MILES` | `500` | Converted to float |
| `FUEL_CORRIDOR_MILES` | `10` | Converted to float |
| `HTTP_TIMEOUT_SECONDS` | `30` | Provider client timeout |
| `SECRET_KEY` | Development fallback | Replace in production |
| `DEBUG` | `True` | Accepts `1`, `true`, `yes` |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated |

## Common gotchas

- A malformed numeric environment value prevents Django settings from importing.
- `ALLOWED_HOSTS` is split on commas without trimming spaces.
- Importing prices does not geocode stops.
- Only `GeocodeStatus.OK` stops can be matched to routes.
- Re-running price import preserves geocode coordinates/status.
- Failed geocodes are skipped unless `--retry-failed` is used.
- The demo uses saved city coordinates and skips endpoint geocoding.
- ORS 401/403 responses fall back to public OSRM routing.
- The routing entrypoint still rejects an entirely missing ORS key before fallback.
- The public OSRM fallback is suitable for development, not a production SLA.
- Fuel prices are static until reimported.
- No production WSGI/ASGI server, static pipeline, or deployment configuration is included.

## Safe validation

Safe and non-mutating:

```powershell
python manage.py check
python manage.py test fuel
```

Mutating or externally costly:

```powershell
python manage.py migrate
python manage.py import_fuel_prices
python manage.py geocode_stops
```

Run mutating commands only when the requested task requires them.
