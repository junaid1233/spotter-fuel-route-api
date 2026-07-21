from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.views.generic import TemplateView

from fuel.serializers import RouteRequestSerializer
from fuel.services.geocoding import GeocodingError, LocationNotInUSAError
from fuel.services.route_fuel import RouteFuelService
from fuel.services.routing import RoutingError


class HealthView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        return Response({"status": "ok"})


class ApiIndexView(APIView):
    """Root URL — lists available API endpoints (browser-friendly)."""

    authentication_classes = []
    permission_classes = []

    def get(self, request):
        base = request.build_absolute_uri("/api/v1/").rstrip("/")
        return Response(
            {
                "service": "Spotter Fuel Route API",
                "demo_map": request.build_absolute_uri("/demo/"),
                "endpoints": {
                    "health": f"{base}/health/",
                    "route": {
                        "url": f"{base}/route/",
                        "methods": ["POST", "GET"],
                        "post_body_example": {
                            "start": "Chicago, IL",
                            "finish": "Denver, CO",
                        },
                        "get_example": (
                            f"{base}/route/?start=Chicago,%20IL&finish=Denver,%20CO"
                        ),
                    },
                },
            }
        )


class DemoMapView(TemplateView):
    template_name = "fuel/demo_map.html"


class RouteView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        if not request.query_params.get("start") and not request.query_params.get(
            "start_lat"
        ):
            base = request.build_absolute_uri("/api/v1/route/")
            return Response(
                {
                    "detail": "Use POST with JSON body, or GET with query parameters.",
                    "post": {
                        "url": base,
                        "content_type": "application/json",
                        "body": {
                            "start": "Chicago, IL",
                            "finish": "Denver, CO",
                        },
                    },
                    "get_example": (
                        f"{base}?start=Chicago,%20IL&finish=Denver,%20CO"
                    ),
                }
            )
        payload = self._query_to_payload(request)
        return self._build_route_response(payload)

    def post(self, request):
        serializer = RouteRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return self._build_route_response(serializer.validated_data)

    def _query_to_payload(self, request) -> dict:
        qp = request.query_params
        payload: dict = {}
        if qp.get("start"):
            payload["start"] = qp.get("start")
        if qp.get("finish"):
            payload["finish"] = qp.get("finish")
        for key in ("start_lat", "start_lng", "finish_lat", "finish_lng"):
            if qp.get(key) is not None and qp.get(key) != "":
                payload[key] = float(qp.get(key))
        serializer = RouteRequestSerializer(data=payload)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data

    def _build_route_response(self, data: dict) -> Response:
        service = RouteFuelService()
        try:
            result = service.compute(
                start_text=data.get("start"),
                finish_text=data.get("finish"),
                start_lat=data.get("start_lat"),
                start_lng=data.get("start_lng"),
                finish_lat=data.get("finish_lat"),
                finish_lng=data.get("finish_lng"),
            )
        except LocationNotInUSAError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except GeocodingError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except RoutingError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        payload = {
            "distance_miles": result.distance_miles,
            "mpg": result.mpg,
            "max_range_miles": result.max_range_miles,
            "route": result.route_geojson,
            "fuel_stops": result.fuel_stops,
            "total_fuel_cost_usd": result.total_fuel_cost_usd,
            "corridor_stops_matched": result.corridor_stops_matched,
            "external_api_calls": result.external_api_calls,
            "start": result.start,
            "finish": result.finish,
        }
        if result.fuel_planning_warning:
            payload["fuel_planning_warning"] = result.fuel_planning_warning
        return Response(payload)
