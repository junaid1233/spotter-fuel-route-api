from django.contrib import admin

from fuel.models import TruckStop


@admin.register(TruckStop)
class TruckStopAdmin(admin.ModelAdmin):
    list_display = (
        "opis_id",
        "name",
        "city",
        "state",
        "min_retail_price",
        "geocode_status",
    )
    list_filter = ("geocode_status", "state")
    search_fields = ("name", "city", "address", "opis_id")
