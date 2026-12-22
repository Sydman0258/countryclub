from django.contrib import admin

from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "property",
        "check_in",
        "check_out",
        "guests",
        "total_price",
        "status",
    )
    list_filter = ("status", "property")
    search_fields = ("user__email", "property__name")
    date_hierarchy = "check_in"
    list_select_related = ("user", "property")
    readonly_fields = ("created_at", "updated_at")
