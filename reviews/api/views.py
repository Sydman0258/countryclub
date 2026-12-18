from django.db.models import Q
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from ..models import Review
from .serializers import ReviewSerializer


class ReviewViewSet(viewsets.ModelViewSet):
    """
    Property reviews.

    * Anyone can read approved reviews (``?property=<slug>`` to filter).
    * A guest can review a property once, after a completed stay. New and
      edited reviews wait for staff approval.
    * Guests edit/delete only their own reviews. Staff moderate
      (approve / reject) and may delete any review, but cannot edit text.
    """

    serializer_class = ReviewSerializer
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    throttle_classes = [ScopedRateThrottle]

    def get_throttles(self):
        self.throttle_scope = "review-create" if self.action == "create" else None
        return super().get_throttles()

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [permissions.AllowAny()]

        if self.action in ("approve", "reject"):
            return [permissions.IsAdminUser()]

        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        queryset = Review.objects.select_related("user", "property")

        if self.action in ("update", "partial_update"):
            # Nobody edits another person's words, staff included.
            return queryset.filter(user=user)

        if user.is_authenticated and user.is_staff:
            visible = queryset
        elif self.action == "destroy":
            visible = queryset.filter(user=user)
        elif user.is_authenticated:
            visible = queryset.filter(Q(is_approved=True) | Q(user=user))
        else:
            visible = queryset.filter(is_approved=True)

        property_slug = self.request.query_params.get("property")

        if self.action == "list" and property_slug:
            visible = visible.filter(property__slug=property_slug)

        return visible

    @action(detail=False, methods=["get"])
    def mine(self, request):
        """The caller's own reviews in every moderation state."""
        queryset = Review.objects.select_related("user", "property").filter(
            user=request.user
        )
        page = self.paginate_queryset(queryset)
        serializer = self.get_serializer(page, many=True)

        return self.get_paginated_response(serializer.data)

    def _moderate(self, approved):
        review = self.get_object()
        review.is_approved = approved
        review.save(update_fields=["is_approved", "updated_at"])

        return Response(self.get_serializer(review).data)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        return self._moderate(True)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        return self._moderate(False)
