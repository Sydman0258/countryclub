from django.contrib import admin

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = (
        "property",
        "user",
        "rating",
        "is_verified",
        "is_approved",
        "created_at",
    )
    list_filter = ("is_approved", "is_verified", "rating")
    search_fields = ("title", "comment", "user__email", "property__name")
    list_select_related = ("user", "property")
    readonly_fields = ("created_at", "updated_at")
    actions = ["approve_reviews", "reject_reviews"]

    @admin.action(description="Approve selected reviews")
    def approve_reviews(self, request, queryset):
        queryset.update(is_approved=True)

    @admin.action(description="Reject (hide) selected reviews")
    def reject_reviews(self, request, queryset):
        queryset.update(is_approved=False)
