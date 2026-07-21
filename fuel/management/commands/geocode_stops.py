import time

from django.core.management.base import BaseCommand
from django.utils import timezone

from fuel.models import GeocodeStatus, TruckStop
from fuel.services.geocoding import geocode_stop_address


class Command(BaseCommand):
    help = "Geocode truck stops via OpenRouteService (resumable, rate-limit friendly)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--limit",
            type=int,
            default=0,
            help="Max stops to geocode this run (0 = no limit).",
        )
        parser.add_argument(
            "--sleep",
            type=float,
            default=1.1,
            help="Seconds to wait between API calls.",
        )
        parser.add_argument(
            "--retry-failed",
            action="store_true",
            help="Include previously failed stops.",
        )

    def handle(self, *args, **options):
        statuses = [GeocodeStatus.PENDING]
        if options["retry_failed"]:
            statuses.append(GeocodeStatus.FAILED)

        qs = TruckStop.objects.filter(geocode_status__in=statuses).order_by("opis_id")
        limit = options["limit"]
        if limit:
            stops = list(qs[:limit])
        else:
            stops = list(qs)
        total = len(stops)
        if total == 0:
            self.stdout.write(self.style.WARNING("No stops to geocode."))
            return

        ok = failed = 0
        for idx, stop in enumerate(stops, start=1):
            point = geocode_stop_address(stop.city, stop.state, stop.address)
            if point is None:
                stop.geocode_status = GeocodeStatus.FAILED
                stop.save(update_fields=["geocode_status"])
                failed += 1
                self.stdout.write(f"[{idx}/{total}] FAILED opis={stop.opis_id}")
            else:
                stop.lat = point.lat
                stop.lng = point.lng
                stop.geocode_status = GeocodeStatus.OK
                stop.geocoded_at = timezone.now()
                stop.save(
                    update_fields=["lat", "lng", "geocode_status", "geocoded_at"]
                )
                ok += 1
                self.stdout.write(
                    f"[{idx}/{total}] OK opis={stop.opis_id} ({point.lat:.4f}, {point.lng:.4f})"
                )
            if idx < total:
                time.sleep(options["sleep"])

        self.stdout.write(self.style.SUCCESS(f"Geocoding done: {ok} ok, {failed} failed."))
