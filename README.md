# Spotter Fuel Route API

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.1-092E20?logo=django&logoColor=white)
![Django REST Framework](https://img.shields.io/badge/DRF-3.15-A30000)

A Django REST API that calculates a driving route between two US locations and recommends cost-efficient fuel stops along the way.

The response includes the route as GeoJSON, trip distance, suggested fuel purchases, estimated total fuel cost, and the number of external API calls made.

## Features

- Accepts US city/state names or latitude/longitude coordinates
- Returns a road route as a GeoJSON `LineString`
- Finds geocoded truck stops within a configurable route corridor
- Uses a partial-fill strategy to reduce the estimated fuel cost
- Uses the minimum retail price recorded for each OPIS truck-stop ID
- Makes only one OpenRouteService directions request per route calculation
- Geocodes the fuel-stop dataset ahead of time, not during route requests
- Includes a browser-based Leaflet map demo
- Supports both `GET` and `POST` route requests

## Tech stack

- Python 3.10+
- Django 5.1
- Django REST Framework
- SQLite
- OpenRouteService
- HTTPX
- Leaflet and OpenStreetMap

## Quick start

### 1. Get the project

Clone the repository with GitHub Desktop, or use Git:

```bash
git clone <repository-url>
cd spotter-fuel-route-api
```

### 2. Create a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure the environment

Create `.env` from the included example:

```powershell
Copy-Item .env.example .env
```

On macOS or Linux:

```bash
cp .env.example .env
```

Create a free [OpenRouteService API key](https://openrouteservice.org/dev/#/signup), then add it to `.env`:

```env
ORS_API_KEY=your_key_here
```

### 5. Prepare the database

```bash
python manage.py migrate
python manage.py import_fuel_prices
```

Geocode enough fuel stops for the route you want to test:

```bash
python manage.py geocode_stops --limit 100
```

### 6. Run the server

```bash
python manage.py runserver
```

Open:

- API index: <http://127.0.0.1:8000/>
- Interactive map: <http://127.0.0.1:8000/demo/>
- Health check: <http://127.0.0.1:8000/api/v1/health/>

## API endpoints

- `GET /` — service information and endpoint links
- `GET /demo/` — Leaflet route-planning demo
- `GET /api/v1/health/` — API health check
- `GET /api/v1/route/` — calculate a route using query parameters
- `POST /api/v1/route/` — calculate a route using a JSON body
- `/admin/` — Django administration

The API currently has no authentication. Do not expose it publicly without adding suitable access control and rate limiting.

## Calculate a route

### POST with location names

```bash
curl -X POST http://127.0.0.1:8000/api/v1/route/ \
  -H "Content-Type: application/json" \
  -d '{"start":"Chicago, IL","finish":"Denver, CO"}'
```

Request body:

```json
{
  "start": "Chicago, IL",
  "finish": "Denver, CO"
}
```

### POST with coordinates

Coordinates skip geocoding for the supplied endpoint:

```json
{
  "start_lat": 41.8781,
  "start_lng": -87.6298,
  "finish_lat": 39.7392,
  "finish_lng": -104.9903
}
```

Each endpoint must be supplied as either a location name or a complete latitude/longitude pair. Names and coordinates may also be mixed.

### GET example

```text
http://127.0.0.1:8000/api/v1/route/?start=Chicago%2C%20IL&finish=Denver%2C%20CO
```

### Response

```json
{
  "distance_miles": 1003.42,
  "mpg": 10.0,
  "max_range_miles": 500.0,
  "route": {
    "type": "Feature",
    "geometry": {
      "type": "LineString",
      "coordinates": []
    },
    "properties": {}
  },
  "fuel_stops": [
    {
      "opis_id": 123,
      "name": "Example Truck Stop",
      "city": "Example City",
      "state": "NE",
      "location": {
        "lat": 41.0,
        "lng": -100.0
      },
      "mile_marker": 450.25,
      "price_per_gallon": 3.499,
      "gallons": 45.0,
      "cost_usd": 157.46
    }
  ],
  "total_fuel_cost_usd": 315.2,
  "corridor_stops_matched": 12,
  "external_api_calls": {},
  "start": {
    "lat": 41.8781,
    "lng": -87.6298,
    "label": "Chicago, IL"
  },
  "finish": {
    "lat": 39.7392,
    "lng": -104.9903,
    "label": "Denver, CO"
  }
}
```

The values above are illustrative. Actual distance, stops, prices, and API-call counts depend on the provider response and the locally geocoded dataset. If the available stops cannot produce a valid fuel plan, the response still includes the route and adds a `fuel_planning_warning`.

### Common errors

- `400 Bad Request` — missing input, invalid input, failed geocoding, or a location outside the USA
- `502 Bad Gateway` — OpenRouteService could not return a driving route

## Fuel data and geocoding

The bundled `fuel-prices-for-be-assessment.csv` is imported into SQLite. When a truck-stop ID appears more than once, the importer keeps its lowest retail price.

```bash
python manage.py import_fuel_prices
python manage.py import_fuel_prices --csv path/to/prices.csv
```

Truck stops must have coordinates before they can be matched to a route. Geocoding is resumable: successfully processed stops are skipped on later runs.

```bash
python manage.py geocode_stops
python manage.py geocode_stops --limit 500
python manage.py geocode_stops --sleep 1.5
python manage.py geocode_stops --retry-failed
```

The dataset contains roughly 8,000 unique stops. At about one request per second, a complete geocoding run can take more than two hours and may be subject to your OpenRouteService plan's limits.

## Configuration

Supported environment variables:

- `ORS_API_KEY` — OpenRouteService API key; required for geocoding and routing
- `ORS_BASE_URL` — API base URL; defaults to `https://api.openrouteservice.org`
- `FUEL_MPG` — vehicle fuel efficiency; defaults to `10`
- `FUEL_MAX_RANGE_MILES` — full-tank range; defaults to `500`
- `FUEL_CORRIDOR_MILES` — maximum stop distance from the route; defaults to `10`
- `HTTP_TIMEOUT_SECONDS` — external request timeout; defaults to `30`
- `SECRET_KEY` — Django secret key; replace the development value in production
- `DEBUG` — Django debug mode; defaults to `True`
- `ALLOWED_HOSTS` — comma-separated allowed hosts; defaults to `localhost,127.0.0.1`

## How it works

```text
Request
  |
  +-- Geocode start and finish when coordinates are not supplied
  |
  +-- Request one driving route from OpenRouteService
  |
  +-- Decode route geometry and calculate cumulative mileage
  |
  +-- Filter local truck stops by bounding box and route corridor
  |
  +-- Select fuel stops and purchase amounts
  |
  +-- Return GeoJSON, fuel plan, cost, and API-call counts
```

Key modules:

```text
fuel/
├── views.py                         API and demo views
├── serializers.py                   Request validation
├── management/commands/
│   ├── import_fuel_prices.py        CSV importer
│   └── geocode_stops.py             Resumable stop geocoding
└── services/
    ├── route_fuel.py                Route-planning orchestration
    ├── geocoding.py                 US location geocoding
    ├── routing.py                   OpenRouteService directions
    ├── stop_matching.py             Route-corridor matching
    └── fuel_optimizer.py            Fuel purchase optimization
```

## Assumptions and limitations

- Routes and textual locations are restricted to the United States.
- Default vehicle assumptions are 10 MPG and a 500-mile maximum range.
- Cost estimates depend on the bundled price data and successfully geocoded stops.
- Fuel prices are static until the CSV is re-imported.
- SQLite and Django's development server are intended for local development.
- The optimizer estimates fuel purchases; it does not account for live traffic, taxes, vehicle load, elevation, or real-time station availability.

## Tests

Run the Django test suite:

```bash
python manage.py test fuel
```

The tests cover fuel optimization, unreachable routes, cost calculation, route geometry calculations, and the API response with mocked external routing.

## Postman

Import:

```text
postman/Spotter-Fuel-Route.postman_collection.json
```

For a useful fuel-stop demo, choose a route longer than 500 miles and geocode stops along that corridor first.

## Production notes

Before deployment:

- Set a strong `SECRET_KEY`.
- Set `DEBUG=False`.
- Configure `ALLOWED_HOSTS`.
- Add authentication and rate limiting if the API will be public.
- Use a production WSGI or ASGI server.
- Configure static-file handling and a production database as needed.

Production hosting configuration is intentionally not included in this repository.
