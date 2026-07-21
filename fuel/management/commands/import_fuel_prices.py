import csv
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from fuel.models import GeocodeStatus, TruckStop


class Command(BaseCommand):
    help = "Import fuel prices CSV; keeps minimum retail price per OPIS truckstop ID."

    def add_arguments(self, parser):
        parser.add_argument(
            "--csv",
            type=str,
            default=str(settings.FUEL_CSV_PATH),
            help="Path to fuel-prices-for-be-assessment.csv",
        )

    def handle(self, *args, **options):
        csv_path = Path(options["csv"])
        if not csv_path.is_file():
            self.stderr.write(self.style.ERROR(f"CSV not found: {csv_path}"))
            return

        aggregated: dict[int, dict] = {}
        with csv_path.open(newline="", encoding="utf-8-sig") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                opis_id = int(row["OPIS Truckstop ID"].strip())
                price = Decimal(row["Retail Price"].strip())
                existing = aggregated.get(opis_id)
                if existing is None or price < existing["min_retail_price"]:
                    aggregated[opis_id] = {
                        "name": row["Truckstop Name"].strip(),
                        "address": row["Address"].strip(),
                        "city": row["City"].strip(),
                        "state": row["State"].strip()[:2],
                        "min_retail_price": price,
                    }

        created = updated = 0
        for opis_id, data in aggregated.items():
            _, was_created = TruckStop.objects.update_or_create(
                opis_id=opis_id,
                defaults={
                    "name": data["name"],
                    "address": data["address"],
                    "city": data["city"],
                    "state": data["state"],
                    "min_retail_price": data["min_retail_price"],
                },
            )
            if was_created:
                created += 1
            else:
                updated += 1

        pending = TruckStop.objects.filter(geocode_status=GeocodeStatus.PENDING).count()
        self.stdout.write(
            self.style.SUCCESS(
                f"Imported {len(aggregated)} stops ({created} created, {updated} updated). "
                f"{pending} pending geocode."
            )
        )
