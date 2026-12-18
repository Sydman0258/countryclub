from django.db.models import Avg, Count, Q

from .models import Property


def visible_properties(user):
    """Public visitors only see listed properties; staff see everything."""
    queryset = Property.objects.all()

    if user.is_authenticated and user.is_staff:
        return queryset

    return queryset.filter(is_available=True)


def with_rating_stats(queryset):
    """Annotate approved-review statistics without extra queries."""
    approved = Q(reviews__is_approved=True)

    return queryset.annotate(
        average_rating=Avg("reviews__rating", filter=approved),
        review_count=Count("reviews", filter=approved),
    )
