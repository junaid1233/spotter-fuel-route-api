from decimal import Decimal
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase

from fuel.models import GeocodeStatus, TruckStop
from fuel.services.fuel_optimizer import (
    FuelStopCandidate,
    NoStopsInRangeError,
    PlannedFuelStop,
    plan_fuel_stops,
    total_fuel_cost,
)
from fuel.services.polyline import RoutePoint, build_route_points, project_mile_marker


class FuelOptimizerTests(SimpleTestCase):
    def test_short_trip_no_fuel_stops(self):
        plan = plan_fuel_stops([], 400, mpg=10, max_range_miles=500)
        self.assertEqual(plan, [])

    def test_long_trip_picks_cheaper_stop(self):
        candidates = [
            FuelStopCandidate(1, "A", "X", "IL", 41.0, -87.0, 200, 3.9),
            FuelStopCandidate(2, "B", "Y", "IL", 41.1, -88.0, 250, 2.9),
            FuelStopCandidate(3, "C", "Z", "IL", 41.2, -89.0, 450, 3.5),
        ]
        plan = plan_fuel_stops(candidates, 900, mpg=10, max_range_miles=500)
        self.assertTrue(len(plan) >= 1)
        prices = [p.price_per_gallon for p in plan]
        self.assertIn(2.9, prices)

    def test_unreachable_raises(self):
        candidates = [
            FuelStopCandidate(1, "A", "X", "IL", 41.0, -87.0, 600, 2.9),
        ]
        with self.assertRaises(NoStopsInRangeError):
            plan_fuel_stops(candidates, 900, mpg=10, max_range_miles=500)

    def test_total_cost_sums_stops(self):
        plan = [
            PlannedFuelStop(1, "A", "c", "IL", 0, 0, 10, 3.0, 10.0, 30.0),
            PlannedFuelStop(2, "B", "c", "IL", 0, 0, 20, 2.5, 20.0, 50.0),
        ]
        self.assertEqual(total_fuel_cost(plan), 80.0)


class PolylineTests(SimpleTestCase):
    def test_build_route_points_accumulates_miles(self):
        coords = [
            [-87.6298, 41.8781],
            [-87.0, 42.0],
            [-86.0, 42.5],
        ]
        points = build_route_points(coords)
        self.assertEqual(len(points), 3)
        self.assertEqual(points[0].mile, 0.0)
        self.assertGreater(points[-1].mile, 50)

    def test_project_mile_marker_on_route(self):
        route = [
            RoutePoint(41.0, -87.0, 0),
            RoutePoint(42.0, -86.0, 100),
        ]
        mile, dist = project_mile_marker(41.5, -86.5, route)
        self.assertGreater(mile, 0)
        self.assertLess(dist, 30)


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
        from fuel.services.geocoding import GeoPoint
        from fuel.services.routing import RouteResult

        mock_geocode.side_effect = [
            GeoPoint(41.8781, -87.6298, "Chicago, IL"),
            GeoPoint(39.7392, -104.9903, "Denver, CO"),
        ]
        mock_route.return_value = RouteResult(
            coordinates=[
                [-87.6298, 41.8781],
                [-104.9903, 39.7392],
            ],
            distance_miles=450.0,
        )

        response = self.client.post(
            "/api/v1/route/",
            data={"start": "Chicago, IL", "finish": "Denver, CO"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["distance_miles"], 450.0)
        self.assertEqual(body["route"]["geometry"]["type"], "LineString")
        self.assertIn("fuel_stops", body)
        self.assertEqual(mock_route.call_count, 1)

    def test_rejects_invalid_start_latitude(self):
        response = self.client.post(
            "/api/v1/route/",
            data={
                "start_lat": 91,
                "start_lng": -87.6298,
                "finish": "Denver, CO",
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("start_lat", response.json())

    def test_rejects_invalid_start_longitude(self):
        response = self.client.post(
            "/api/v1/route/",
            data={
                "start_lat": 41.8781,
                "start_lng": -181,
                "finish": "Denver, CO",
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("start_lng", response.json())

    def test_rejects_incomplete_start_coordinates(self):
        response = self.client.post(
            "/api/v1/route/",
            data={
                "start_lat": 41.8781,
                "finish": "Denver, CO",
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("start", response.json())

    def test_rejects_invalid_finish_latitude(self):
        response = self.client.post(
            "/api/v1/route/",
            data={
                "start": "Chicago, IL",
                "finish_lat": 91,
                "finish_lng": -104.9903,
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("finish_lat", response.json())

    def test_rejects_invalid_finish_longitude(self):
        response = self.client.post(
            "/api/v1/route/",
            data={
                "start": "Chicago, IL",
                "finish_lat": 39.7392,
                "finish_lng": -181,
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("finish_lng", response.json())

    def test_rejects_incomplete_finish_coordinates(self):
        response = self.client.post(
            "/api/v1/route/",
            data={
                "start": "Chicago, IL",
                "finish_lat": 39.7392,
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("finish", response.json())
