def hub_context(request):
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {"unread_notifications": 0, "unread_messages": 0, "open_ticket_count": 0, "is_campus_staff": False}
    unread_messages = user.messagereceipt_set.filter(user=user, state="DELIVERED").exclude(message__sender=user).count()
    if user.role == "DEPARTMENT_STAFF":
        managed_departments = user.managed_departments.values("pk")
        open_ticket_count = user.__class__.objects.filter(
            tickets__department_id__in=managed_departments,
            tickets__status__in=("SUBMITTED", "WAITING_REVIEW", "IN_PROGRESS"),
        ).distinct().count()
    elif user.role in {"ADMIN", "VICE_ADMIN"}:
        open_ticket_count = user.__class__.objects.filter(
            tickets__status__in=("SUBMITTED", "WAITING_REVIEW", "IN_PROGRESS"),
        ).distinct().count()
    else:
        open_ticket_count = user.tickets.exclude(status__in=("RESOLVED", "CLOSED", "REJECTED")).count()
    return {
        "unread_notifications": user.notifications.filter(is_read=False).count(),
        "unread_messages": unread_messages,
        "open_ticket_count": open_ticket_count,
        "is_campus_staff": user.role in {"ADMIN", "VICE_ADMIN", "DEPARTMENT_STAFF", "GUARD"},
    }
