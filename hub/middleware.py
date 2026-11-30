from django.shortcuts import redirect
from django.utils import timezone


class CampusAccountGateMiddleware:
    """Keep unapproved and deactivated demo accounts in their service area."""

    allowed_prefixes = (
        "/accounts/eligibility/",
        "/accounts/reactivate/",
        "/accounts/deactivate/",
        "/accounts/logout/",
        "/accounts/recovery/",
        "/settings/",
        "/tickets/",
        "/profile/",
        "/notifications/",
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if user and user.is_authenticated and not user.is_superuser:
            if user.deactivated_at and not request.path_info.startswith(("/accounts/reactivate/", "/accounts/logout/")):
                return redirect("account-reactivate")
            if user.role not in {"ADMIN", "VICE_ADMIN"} and user.eligibility_status != "APPROVED":
                if not request.path_info.startswith(self.allowed_prefixes):
                    return redirect("eligibility-status")
            elif user.eligibility_status == "APPROVED" and not user.deactivated_at:
                from .models import CampusUser
                CampusUser.objects.filter(pk=user.pk).update(online_at=timezone.now())
        return self.get_response(request)
