from datetime import date, datetime, timedelta
import uuid
from functools import wraps

from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.forms import SetPasswordForm
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.http import Http404, HttpResponseForbidden, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from .forms import (
    AnnouncementForm, BuildingForm, CampusGroupForm, CampusTaskForm,
    CommunityChannelForm, CommunityForm, CreditAppealForm, CreditPolicyForm,
    DashboardPanelsForm, DepartmentForm, DepartmentStaffAssignmentForm,
    EligibilityReviewForm, EventAttendanceForm, EventForm, FloorPlanForm,
    GroupMembershipForm, NavigationRequestForm, OfficialChannelForm,
    ProfileSettingsForm, RecoveryForm, ReportReviewForm, SignupForm,
    StaffAccountForm, TicketForm, TicketReplyForm, TicketReviewForm,
    VideoAvatarRequestForm, VisitorPassForm,
)
from .models import (
    ActivityEvent, Announcement, AnnouncementComment, AnnouncementReaction,
    AuditLog, Building, CampusEvent, CampusGroup, CampusTask, CampusUser,
    Community, CommunityChannel, Conversation, ConversationMember, CreditAppeal,
    CreditPolicy, CreditTransaction, Department, DepartmentStaff,
    EventAttendance, FloorPlan, Friendship,
    GroupMembership, Message, MessageReceipt, NavigationRequest, Notification,
    OfficialChannel, Report, SupportTicket, TicketMessage, UserControl,
    VisitorLog, VisitorPass,
)

User = get_user_model()


def roles(*allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapped(request, *args, **kwargs):
            if request.user.role not in allowed_roles:
                return HttpResponseForbidden("This staff workspace is restricted.")
            return view_func(request, *args, **kwargs)
        return wrapped
    return decorator


def can_manage_department(user, department):
    if not user or not user.is_authenticated:
        return False
    if user.role in (CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN):
        return True
    return user.role == CampusUser.Role.DEPARTMENT_STAFF and DepartmentStaff.objects.filter(
        user=user, department=department, can_publish=True,
        department__active=True, department__status=Department.Status.ACTIVE,
    ).exists()


def can_manage_community(user, community):
    if not user or not user.is_authenticated:
        return False
    if user.role in (CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN):
        return True
    return user.role == CampusUser.Role.DEPARTMENT_STAFF and bool(community.department_id) and DepartmentStaff.objects.filter(
        user=user, department_id=community.department_id, can_manage_community=True,
        department__active=True, department__status=Department.Status.ACTIVE,
    ).exists()


def can_access_official_channel(user, channel):
    if not user or not user.is_authenticated or not channel.is_active:
        return False
    department = channel.department
    if not department.active or department.status != Department.Status.ACTIVE:
        return False
    if channel.audience_role and channel.audience_role != user.role:
        return False
    if channel.audience_program and channel.audience_program != user.program:
        return False
    if department.public:
        return True
    return user.role in (CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN) or DepartmentStaff.objects.filter(
        department=department, user=user
    ).exists()


def can_access_community(user, community):
    if not user or not user.is_authenticated:
        return False
    if community.department_id:
        department = community.department
        if not department.active or department.status != Department.Status.ACTIVE:
            return False
        assigned_staff = DepartmentStaff.objects.filter(department=department, user=user).exists()
        if not department.public and user.role not in (CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN) and not assigned_staff:
            return False
    if user.role in (CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN) or community.is_public:
        return True
    if community.group_id:
        return community.group.members.filter(pk=user.pk).exists()
    return bool(
        community.department_id
        and DepartmentStaff.objects.filter(department=community.department, user=user).exists()
    )


def can_access_community_channel(user, channel):
    return bool(channel and can_access_community(user, channel.community))


def user_suppresses_author(viewer, author):
    if not viewer or not viewer.is_authenticated or not author or viewer.pk == author.pk:
        return False
    return UserControl.objects.filter(
        Q(owner=viewer, target=author, kind__in=(UserControl.Kind.BLOCK, UserControl.Kind.MUTE))
        | Q(owner=author, target=viewer, kind=UserControl.Kind.BLOCK)
    ).exists()


def controls_block_interaction(sender, recipient):
    return UserControl.objects.filter(
        Q(owner=sender, target=recipient, kind=UserControl.Kind.BLOCK)
        | Q(owner=recipient, target=sender, kind__in=(UserControl.Kind.BLOCK, UserControl.Kind.RESTRICT))
    ).exists()


NOTIFICATION_PREFERENCE_BY_KIND = {
    "REACTION": "social",
    "COMMENT": "social",
    "FRIEND": "social",
    "MESSAGE": "social",
    "MESSAGE_REQUEST": "social",
    "EVENT": "events",
    "EVENT_RSVP": "events",
    "TICKET": "support",
}


def create_notification(recipient, title, body="", kind="INFO", link="", actor=None):
    if not recipient or not recipient.notifications_enabled:
        return None
    preference = NOTIFICATION_PREFERENCE_BY_KIND.get(kind)
    stored_preferences = getattr(recipient, "dashboard_preferences", {})
    categories = stored_preferences.get("notification_categories", {}) if isinstance(stored_preferences, dict) else {}
    if preference and isinstance(categories, dict) and categories.get(preference) is False:
        return None
    # Only social notification call sites pass an actor; support/review alerts stay available.
    if actor and getattr(actor, "is_authenticated", False) and actor.pk != recipient.pk:
        muted_by_recipient = UserControl.objects.filter(
            owner=recipient, target=actor, kind=UserControl.Kind.MUTE
        ).exists()
        if controls_block_interaction(actor, recipient) or muted_by_recipient:
            return None
    local_now = timezone.localtime().time()
    start, end = recipient.quiet_hours_start, recipient.quiet_hours_end
    if start and end:
        quiet = start <= local_now < end if start < end else local_now >= start or local_now < end
        if quiet:
            return None
    return Notification.objects.create(recipient=recipient, title=title[:140], body=body, kind=kind, link=link[:300])


def record_activity(user, summary, points=0, is_public=False, policy_key=None):
    if not user or not user.is_authenticated:
        return None
    activity = ActivityEvent.objects.create(user=user, summary=summary[:160], points=max(0, points), is_public=is_public)
    policy = CreditPolicy.objects.filter(action_key=policy_key, enabled=True).first() if policy_key else None
    if policy and policy.amount:
        awarded = CreditTransaction.objects.filter(
            user=user, category="POLICY", reason__startswith=f"[{policy.action_key}]",
            created_at__date=timezone.localdate(),
        ).count()
        if awarded < policy.daily_limit:
            user.credit_balance += policy.amount
            user.save(update_fields=["credit_balance"])
            CreditTransaction.objects.create(user=user, actor=user, amount=policy.amount,
                reason=f"[{policy.action_key}] {policy.label}"[:240], category="POLICY")
    return activity


def visible_feed(user=None):
    audience = Q(audience=Announcement.Audience.PUBLIC)
    logged_in = bool(user and user.is_authenticated)
    if logged_in:
        audience |= Q(audience=Announcement.Audience.ALL) | Q(author=user)
        audience |= Q(audience=Announcement.Audience.ROLE, audience_role=user.role)
        audience |= Q(audience=Announcement.Audience.PROGRAM, audience_program=user.program)
        audience |= Q(audience=Announcement.Audience.GROUP, audience_group__members=user)
    posts = Announcement.objects.filter(
        audience, published=True, department__active=True,
        department__status=Department.Status.ACTIVE,
    )
    staff = logged_in and user.role in (CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN, CampusUser.Role.DEPARTMENT_STAFF)
    if not staff:
        posts = posts.filter(department__public=True)
    elif user.role == CampusUser.Role.DEPARTMENT_STAFF:
        posts = posts.filter(Q(department__public=True) | Q(department__staff=user))
    if logged_in:
        hidden = UserControl.objects.filter(owner=user, kind__in=(UserControl.Kind.BLOCK, UserControl.Kind.MUTE)).values("target_id")
        blocked_by = UserControl.objects.filter(target=user, kind=UserControl.Kind.BLOCK).values("owner_id")
        posts = posts.exclude(author_id__in=hidden).exclude(author_id__in=blocked_by)
        posts = posts.filter(Q(channel__isnull=True) | Q(channel__audience_role="") | Q(channel__audience_role=user.role) | Q(author=user))
        posts = posts.filter(Q(channel__isnull=True) | Q(channel__audience_program="") | Q(channel__audience_program=user.program) | Q(author=user))
    else:
        posts = posts.filter(Q(channel__isnull=True) | Q(channel__audience_role="", channel__audience_program=""))
    return posts.distinct().select_related("author", "department", "channel").prefetch_related("comments", "reactions")


def shareable_conversations(user, post):
    if not user or not user.is_authenticated:
        return []
    eligible = []
    conversations = user.conversations.filter(is_public=False).prefetch_related(
        "participants__user"
    ).order_by("-created_at")
    for conversation in conversations:
        members = list(conversation.participants.all())
        recipients = [member for member in members if member.user_id != user.pk]
        if not recipients or any(member.state != ConversationMember.State.ACCEPTED for member in members):
            continue
        if any(
            not member.user.is_active
            or member.user.deactivated_at
            or controls_block_interaction(user, member.user)
            or not visible_feed(member.user).filter(pk=post.pk).exists()
            for member in recipients
        ):
            continue
        eligible.append(conversation)
    return eligible


def visible_events(user=None):
    audience = Q(audience=CampusEvent.Audience.PUBLIC)
    logged_in = bool(user and user.is_authenticated)
    if logged_in:
        audience |= Q(audience=CampusEvent.Audience.ALL)
        audience |= Q(audience=CampusEvent.Audience.ROLE, audience_role=user.role)
        audience |= Q(audience=CampusEvent.Audience.PROGRAM, audience_program=user.program)
        audience |= Q(audience=CampusEvent.Audience.GROUP, audience_group__members=user)
    events = CampusEvent.objects.filter(audience).filter(
        Q(department__isnull=True) | Q(department__active=True, department__status=Department.Status.ACTIVE)
    )
    staff = logged_in and user.role in (CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN, CampusUser.Role.DEPARTMENT_STAFF)
    if not staff:
        events = events.filter(Q(department__isnull=True) | Q(department__public=True))
    elif user.role == CampusUser.Role.DEPARTMENT_STAFF:
        events = events.filter(Q(department__isnull=True) | Q(department__public=True) | Q(department__staff=user))
    if logged_in:
        hidden = UserControl.objects.filter(owner=user, kind__in=(UserControl.Kind.BLOCK, UserControl.Kind.MUTE)).values("target_id")
        blocked_by = UserControl.objects.filter(target=user, kind=UserControl.Kind.BLOCK).values("owner_id")
        events = events.exclude(created_by_id__in=hidden).exclude(created_by_id__in=blocked_by)
    return events.distinct().select_related("department", "created_by")


def visible_comments(user, post):
    comments = post.comments.select_related("author")
    if user and user.is_authenticated:
        hidden = UserControl.objects.filter(owner=user, kind__in=(UserControl.Kind.BLOCK, UserControl.Kind.MUTE)).values("target_id")
        blocked_by = UserControl.objects.filter(target=user, kind=UserControl.Kind.BLOCK).values("owner_id")
        comments = comments.exclude(author_id__in=hidden).exclude(author_id__in=blocked_by)
    return comments


def home(request):
    return render(request, "hub/home.html", {
        "departments": Department.objects.filter(active=True, status=Department.Status.ACTIVE, public=True)[:8],
        "posts": visible_feed(request.user)[:4], "events": visible_events(request.user)[:4],
    })


def signup(request):
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("eligibility-status")
    return render(request, "hub/form.html", {"title": "Create demo account", "form": form})


@login_required
def dashboard(request):
    defaults = {"show_quick_access": True, "show_events": True, "show_feed": True, "show_tasks": True, "show_tickets": True}
    prefs = {**defaults, **(request.user.dashboard_preferences or {})}
    form = DashboardPanelsForm(request.POST if request.method == "POST" else None, initial=prefs)
    if request.method == "POST" and form.is_valid():
        preferences = request.user.dashboard_preferences
        preferences = dict(preferences) if isinstance(preferences, dict) else {}
        preferences.update({key: bool(value) for key, value in form.cleaned_data.items()})
        request.user.dashboard_preferences = preferences
        request.user.save(update_fields=["dashboard_preferences"])
        messages.success(request, "Dashboard panels saved.")
        return redirect("dashboard")
    return render(request, "hub/dashboard.html", {
        "posts": visible_feed(request.user)[:5], "events": visible_events(request.user)[:5],
        "tasks": request.user.campus_tasks.filter(completed_at__isnull=True)[:5],
        "tickets": request.user.tickets.order_by("-created_at")[:4],
        "departments": Department.objects.filter(active=True, status=Department.Status.ACTIVE, public=True)[:6],
        "panel_preferences": prefs, "preferences_form": form,
    })


def departments(request):
    return render(request, "hub/departments.html", {"departments": Department.objects.filter(active=True, status=Department.Status.ACTIVE, public=True)})


def department_detail(request, slug):
    department = get_object_or_404(Department, slug=slug, active=True, status=Department.Status.ACTIVE)
    can_manage = can_manage_department(request.user, department)
    if not department.public and not can_manage:
        raise Http404
    form = AnnouncementForm(request.POST or None, user=request.user if request.user.is_authenticated else None, initial={"department": department})
    form.fields["department"].queryset = Department.objects.filter(pk=department.pk)
    if request.method == "POST":
        if not request.user.is_authenticated:
            return redirect("login")
        if not can_manage:
            return HttpResponseForbidden("Only authorized department staff can publish here.")
        if form.is_valid():
            post = form.save(commit=False)
            post.department, post.author = department, request.user
            post.save()
            record_activity(request.user, "Published a department announcement", 1, True, "ANNOUNCEMENT_PUBLISHED")
            messages.success(request, "Announcement published.")
            return redirect("department-detail", slug=slug)
    communities = Community.objects.filter(department=department)
    if not can_manage:
        communities = communities.filter(is_public=True)
    return render(request, "hub/department.html", {
        "department": department,
        "posts": visible_feed(request.user).filter(department=department),
        "official_channels": department.official_channels.filter(is_active=True).filter(
            Q(audience_role="") | Q(audience_role=getattr(request.user, "role", "")),
            Q(audience_program="") | Q(audience_program=getattr(request.user, "program", "")),
        ),
        "communities": communities.prefetch_related("channels"),
        "form": form,
        "can_manage": can_manage,
    })


@login_required
def feed(request):
    posts = visible_feed(request.user)
    selected_date = request.GET.get("date", "")
    if selected_date:
        try:
            posts = posts.filter(created_at__date=date.fromisoformat(selected_date))
        except ValueError:
            selected_date = ""
    posts = list(posts)
    for post in posts:
        post.visible_comments = visible_comments(request.user, post)
    return render(request, "hub/feed.html", {"posts": posts, "selected_date": selected_date})


def announcement_detail(request, pk):
    if request.method not in {"GET", "POST"}:
        return HttpResponseNotAllowed(["GET", "POST"])
    post = get_object_or_404(visible_feed(request.user), pk=pk)
    if request.method == "POST":
        if not request.user.is_authenticated:
            return redirect("login")
        raw_conversation_id = request.POST.get("conversation", "")
        if not raw_conversation_id.isascii() or not raw_conversation_id.isdigit() or len(raw_conversation_id) > 19:
            raise Http404
        conversation_id = int(raw_conversation_id)
        if conversation_id < 1 or conversation_id > 9223372036854775807:
            raise Http404
        conversation = get_object_or_404(
            request.user.conversations.filter(is_public=False), pk=conversation_id
        )
        members = list(conversation.participants.select_related("user"))
        recipients = [member for member in members if member.user_id != request.user.pk]
        if not recipients or any(member.state != ConversationMember.State.ACCEPTED for member in members):
            return HttpResponseForbidden("This conversation is not eligible for forwarding.")
        if any(
            not member.user.is_active
            or member.user.deactivated_at
            or controls_block_interaction(request.user, member.user)
            or not visible_feed(member.user).filter(pk=post.pk).exists()
            for member in recipients
        ):
            return HttpResponseForbidden("This conversation cannot receive the announcement.")

        share_url = request.build_absolute_uri(reverse("announcement-detail", args=[post.pk]))
        shared_message = f"Shared announcement: {post.title}\n{share_url}"[:4000]
        message = Message.objects.create(
            conversation=conversation,
            sender=request.user,
            body=shared_message,
        )
        for member in recipients:
            MessageReceipt.objects.get_or_create(message=message, user=member.user)
        messages.success(request, "Announcement link forwarded to the conversation.")
        return redirect("conversation", pk=conversation.pk)

    return render(request, "hub/announcement_detail.html", {
        "post": post,
        "comments": visible_comments(request.user, post),
        "share_conversations": shareable_conversations(request.user, post),
        "can_manage": can_manage_department(request.user, post.department),
    })


@login_required
def announcement_edit(request, pk):
    if request.method not in {"GET", "POST"}:
        return HttpResponseNotAllowed(["GET", "POST"])
    post = get_object_or_404(Announcement.objects.select_related("department"), pk=pk)
    if not can_manage_department(request.user, post.department):
        return HttpResponseForbidden("Only authorized department publishers can edit this announcement.")
    form = AnnouncementForm(request.POST if request.method == "POST" else None, instance=post, user=request.user)
    if request.method == "POST" and form.is_valid():
        changed_fields = list(form.changed_data)
        with transaction.atomic():
            updated_post = form.save()
            AuditLog.objects.create(
                actor=request.user,
                action="ANNOUNCEMENT_UPDATED",
                entity_type="announcement",
                entity_id=str(updated_post.pk),
                details={"changed_fields": changed_fields},
            )
        messages.success(request, "Announcement updated.")
        return redirect("department-detail", slug=updated_post.department.slug)
    return render(request, "hub/form.html", {"title": "Edit announcement", "form": form})


@login_required
def post_action(request, pk, action):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    if action not in {"like", "comment", "report"}:
        raise Http404
    post = get_object_or_404(visible_feed(request.user), pk=pk)
    if user_suppresses_author(request.user, post.author) or controls_block_interaction(request.user, post.author):
        raise Http404
    if action == "like":
        AnnouncementReaction.objects.update_or_create(announcement=post, user=request.user, defaults={"value": "like"})
        if post.author_id != request.user.pk:
            create_notification(post.author, "Your announcement received a reaction", post.title, "REACTION", reverse("feed"), actor=request.user)
    elif action == "comment":
        body = request.POST.get("body", "").strip()
        if body:
            AnnouncementComment.objects.create(announcement=post, author=request.user, body=body[:2000])
            if post.author_id != request.user.pk:
                create_notification(post.author, "New comment on your announcement", body[:240], "COMMENT", reverse("feed"), actor=request.user)
    else:
        Report.objects.create(reporter=request.user, target_type="announcement", target_id=str(post.pk), reason=request.POST.get("reason", "Reported content").strip()[:2000] or "Reported content")
        AuditLog.objects.create(actor=request.user, action="ANNOUNCEMENT_REPORTED", entity_type="announcement", entity_id=str(post.pk))
    return redirect("feed")


@login_required
def calendar(request):
    events = visible_events(request.user)
    month = request.GET.get("month", "")
    if month:
        try:
            parsed = datetime.strptime(month, "%Y-%m")
            events = events.filter(starts_at__year=parsed.year, starts_at__month=parsed.month)
        except ValueError:
            month = ""
    return render(request, "hub/calendar.html", {"events": events, "selected_month": month or timezone.localdate().strftime("%Y-%m")})


@login_required
def event_detail(request, pk):
    event = get_object_or_404(visible_events(request.user), pk=pk)
    attendance = EventAttendance.objects.filter(event=event, user=request.user).first()
    form = EventAttendanceForm(request.POST or None, instance=attendance)
    if request.method == "POST" and form.is_valid():
        response = form.save(commit=False)
        response.event, response.user = event, request.user
        response.save()
        if event.created_by_id != request.user.pk:
            create_notification(event.created_by, "An event RSVP changed", event.title, "EVENT_RSVP", reverse("event-detail", args=[event.pk]))
        return redirect("event-detail", pk=event.pk)
    can_edit_event = request.user.role in (CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN) or (
        request.user.role == CampusUser.Role.DEPARTMENT_STAFF
        and event.department_id
        and can_manage_department(request.user, event.department)
    )
    return render(request, "hub/event_detail.html", {"event": event, "form": form,
        "going_count": event.attendance.filter(response=EventAttendance.RSVP.GOING).count(),
        "maybe_count": event.attendance.filter(response=EventAttendance.RSVP.MAYBE).count(),
        "can_edit_event": can_edit_event})


@login_required
def event_create(request):
    if request.user.role not in (CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN, CampusUser.Role.DEPARTMENT_STAFF):
        return HttpResponseForbidden()
    form = EventForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        event = form.save(commit=False)
        event.created_by = request.user
        if event.department and not can_manage_department(request.user, event.department):
            return HttpResponseForbidden()
        event.save()
        record_activity(request.user, "Created a campus event", 1, True, "EVENT_CREATED")
        messages.success(request, "Event saved.")
        return redirect("calendar")
    return render(request, "hub/form.html", {"title": "Create event", "form": form})


@login_required
def event_edit(request, pk):
    event = get_object_or_404(CampusEvent, pk=pk)
    if request.user.role not in (CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN, CampusUser.Role.DEPARTMENT_STAFF):
        return HttpResponseForbidden()
    if request.user.role == CampusUser.Role.DEPARTMENT_STAFF and (
        not event.department_id or not can_manage_department(request.user, event.department)
    ):
        return HttpResponseForbidden()
    form = EventForm(request.POST or None, instance=event, user=request.user)
    if request.method == "POST" and form.is_valid():
        new_department = form.cleaned_data.get("department")
        if request.user.role == CampusUser.Role.DEPARTMENT_STAFF and new_department != event.department:
            form.add_error("department", "Department staff cannot move an event outside its assigned department.")
        elif new_department and not can_manage_department(request.user, new_department):
            return HttpResponseForbidden()
        else:
            changed_fields = list(form.changed_data)
            updated_event = form.save(commit=False)
            with transaction.atomic():
                updated_event.save()
                AuditLog.objects.create(
                    actor=request.user,
                    action="EVENT_UPDATED",
                    entity_type="campus_event",
                    entity_id=str(updated_event.pk),
                    details={"changed_fields": changed_fields},
                )
                for attendance in updated_event.attendance.select_related("user").exclude(user=request.user):
                    create_notification(
                        attendance.user,
                        "Campus event updated",
                        updated_event.title,
                        "EVENT",
                        reverse("event-detail", args=[updated_event.pk]),
                    )
            messages.success(request, "Event updated.")
            return redirect("event-detail", pk=updated_event.pk)
    return render(request, "hub/form.html", {"title": "Edit event", "form": form})


@login_required
def task_list(request):
    form = CampusTaskForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        task = form.save(commit=False)
        task.owner = task.created_by = request.user
        task.save()
        record_activity(request.user, "Added a personal task", policy_key="TASK_CREATED")
        return redirect("tasks")
    return render(request, "hub/tasks.html", {"form": form, "tasks": request.user.campus_tasks.order_by("completed_at", "due_at", "created_at")})


@login_required
def task_edit(request, pk):
    task = get_object_or_404(CampusTask, pk=pk, owner=request.user)
    form = CampusTaskForm(request.POST or None, instance=task)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("tasks")
    return render(request, "hub/form.html", {"title": "Edit task", "form": form})


@login_required
def task_action(request, pk, action):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    task = get_object_or_404(CampusTask, pk=pk, owner=request.user)
    if action == "toggle":
        task.completed_at = None if task.completed_at else timezone.now()
        task.save(update_fields=["completed_at"])
    elif action == "delete":
        task.delete()
    else:
        raise Http404
    return redirect("tasks")


@login_required
def tickets(request):
    form = TicketForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        ticket = form.save(commit=False)
        ticket.owner = request.user
        ticket.save()
        messages.success(request, "Support request submitted.")
        return redirect("tickets")
    return render(request, "hub/tickets.html", {"form": form, "tickets": request.user.tickets.order_by("-created_at")})


def recovery(request):
    form = RecoveryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = User.objects.filter(username=form.cleaned_data["username"], is_active=True).first()
        if user:
            SupportTicket.objects.create(owner=user, ticket_type=SupportTicket.Type.RECOVERY,
                subject="Password recovery review", body=form.cleaned_data["details"], status=SupportTicket.Status.WAITING)
        messages.success(request, "If the demo username exists, a staff-reviewed recovery ticket was created. Credits are unchanged.")
        return redirect("login")
    return render(request, "hub/form.html", {"title": "Request account recovery", "form": form})


@login_required
def ticket_detail(request, pk):
    ticket = get_object_or_404(SupportTicket, pk=pk)
    staff = request.user.role in (CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN) or (
        request.user.role == CampusUser.Role.DEPARTMENT_STAFF and ticket.department_id
        and DepartmentStaff.objects.filter(user=request.user, department_id=ticket.department_id).exists()
    )
    if ticket.owner_id != request.user.pk and not staff:
        raise Http404
    if ticket.ticket_type == SupportTicket.Type.RECOVERY and request.user.role != CampusUser.Role.ADMIN and ticket.owner_id != request.user.pk:
        raise Http404
    form = TicketReplyForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        TicketMessage.objects.create(ticket=ticket, sender=request.user, body=form.cleaned_data["body"], is_internal=False)
        if staff:
            ticket.reviewer, ticket.status = request.user, SupportTicket.Status.RESPONDED
            ticket.save(update_fields=["reviewer", "status", "updated_at"])
            create_notification(ticket.owner, "A support ticket received a reply", ticket.subject, "TICKET", reverse("ticket-detail", args=[ticket.pk]))
        AuditLog.objects.create(actor=request.user, action="TICKET_MESSAGE_ADDED", entity_type="ticket", entity_id=str(ticket.pk))
        return redirect("ticket-detail", pk=ticket.pk)
    return render(request, "hub/ticket_detail.html", {"ticket": ticket, "form": form,
        "replies": ticket.messages.filter(is_internal=False).select_related("sender"), "is_staff": staff})


@login_required
def messages_home(request):
    official_channels = list(OfficialChannel.objects.filter(
        is_active=True,
        department__active=True,
        department__status=Department.Status.ACTIVE,
    ).filter(
        Q(audience_role="") | Q(audience_role=request.user.role),
        Q(audience_program="") | Q(audience_program=request.user.program),
    ).select_related("department").order_by("department__name", "name"))
    official_channels = [channel for channel in official_channels if can_access_official_channel(request.user, channel)]
    communities = Community.objects.filter(
        Q(department__isnull=True) |
        Q(department__active=True, department__status=Department.Status.ACTIVE),
    ).prefetch_related("channels").select_related("department", "group").order_by("name")
    public_communities = [community for community in communities if can_access_community(request.user, community)]
    return render(request, "hub/messages.html", {
        "conversations": request.user.conversations.all().order_by("-created_at"),
        "official_channels": official_channels,
        "public_communities": public_communities,
    })


def _join_channel_conversation(request, channel, channel_field):
    other_channel_field = "community_channel" if channel_field == "official_channel" else "official_channel"
    filters = {
        channel_field: channel,
        f"{other_channel_field}__isnull": True,
        "is_public": False,
    }
    with transaction.atomic():
        conversation = Conversation.objects.filter(**filters).order_by("pk").first()
        if conversation is None:
            conversation = Conversation.objects.create(
                title=channel.name, is_public=False, **{channel_field: channel}
            )
        membership, created = ConversationMember.objects.get_or_create(
            conversation=conversation,
            user=request.user,
            defaults={"state": ConversationMember.State.ACCEPTED},
        )
        if not created and membership.state == ConversationMember.State.REQUESTED:
            membership.state = ConversationMember.State.ACCEPTED
            membership.save(update_fields=["state"])
    return redirect("conversation", pk=conversation.pk)


@login_required
def official_channel_conversation(request, pk):
    channel = get_object_or_404(OfficialChannel.objects.select_related("department"), pk=pk)
    if not can_access_official_channel(request.user, channel):
        raise Http404
    return _join_channel_conversation(request, channel, "official_channel")


@login_required
def community_channel_conversation(request, pk):
    channel = get_object_or_404(
        CommunityChannel.objects.select_related("community__department", "community__group"), pk=pk
    )
    if not can_access_community_channel(request.user, channel):
        raise Http404
    return _join_channel_conversation(request, channel, "community_channel")


@login_required
def start_message(request):
    if request.method == "POST":
        recipient = User.objects.filter(username=request.POST.get("username", "").strip(), is_active=True).first()
        if not recipient or recipient == request.user or controls_block_interaction(request.user, recipient):
            messages.error(request, "This message cannot be started.")
        else:
            conversation = Conversation.objects.create(title=f"{request.user.display_name} · {recipient.display_name}")
            ConversationMember.objects.create(conversation=conversation, user=request.user, state=ConversationMember.State.ACCEPTED)
            ConversationMember.objects.create(conversation=conversation, user=recipient, state=ConversationMember.State.REQUESTED)
            create_notification(
                recipient,
                "New private message request",
                request.user.display_name or request.user.username,
                "MESSAGE_REQUEST",
                reverse("conversation", args=[conversation.pk]),
                actor=request.user,
            )
            return redirect("conversation", pk=conversation.pk)
    return render(request, "hub/form.html", {"title": "Start a private message", "form": None})


@login_required
def conversation(request, pk):
    conversation = get_object_or_404(
        Conversation.objects.select_related(
            "official_channel__department",
            "community_channel__community__department",
            "community_channel__community__group",
        ),
        pk=pk,
    )
    is_channel = bool(conversation.official_channel_id or conversation.community_channel_id)
    if (conversation.official_channel_id and conversation.community_channel_id) or (is_channel and conversation.is_public):
        raise Http404
    if conversation.official_channel_id and not can_access_official_channel(request.user, conversation.official_channel):
        raise Http404
    if conversation.community_channel_id and not can_access_community_channel(request.user, conversation.community_channel):
        raise Http404
    mine = ConversationMember.objects.filter(conversation=conversation, user=request.user).first()
    if mine is None:
        raise Http404
    members = list(conversation.participants.select_related("user"))
    other_users = [member.user for member in members if member.user_id != request.user.pk]
    if not is_channel and not conversation.is_public and UserControl.objects.filter(kind=UserControl.Kind.BLOCK).filter(
        Q(owner=request.user, target__in=other_users) | Q(owner__in=other_users, target=request.user)
    ).exists():
        raise Http404
    if request.method == "POST":
        if request.POST.get("accept") and mine.state == ConversationMember.State.REQUESTED:
            mine.state = ConversationMember.State.ACCEPTED
            mine.save(update_fields=["state"])
        elif request.POST.get("reject") and mine.state == ConversationMember.State.REQUESTED:
            mine.delete()
            return redirect("messages")
        elif request.POST.get("body"):
            blocked = not is_channel and any(controls_block_interaction(request.user, other) for other in other_users)
            pending = not is_channel and not conversation.is_public and any(m.user_id != request.user.pk and m.state != ConversationMember.State.ACCEPTED for m in members)
            if blocked or pending:
                messages.error(request, "This conversation cannot accept another message yet.")
            else:
                body = request.POST.get("body", "").strip()[:4000]
                if body:
                    msg = Message.objects.create(conversation=conversation, sender=request.user, body=body, anonymous_to_peers=conversation.is_public and bool(request.POST.get("anonymous")))
                    for member in conversation.participants.exclude(user=request.user):
                        MessageReceipt.objects.get_or_create(message=msg, user=member.user)
                        if not conversation.is_public:
                            create_notification(
                                member.user,
                                "New channel message" if is_channel else "New private message",
                                request.user.display_name or request.user.username,
                                "MESSAGE",
                                reverse("conversation", args=[conversation.pk]),
                                actor=request.user,
                            )
        elif request.POST.get("control") in UserControl.Kind.values and other_users and not is_channel:
            UserControl.objects.get_or_create(owner=request.user, target=other_users[0], kind=request.POST["control"])
        return redirect("conversation", pk=pk)
    msgs = conversation.messages.select_related("sender").prefetch_related("receipts")
    if is_channel:
        hidden = UserControl.objects.filter(
            owner=request.user, kind__in=(UserControl.Kind.BLOCK, UserControl.Kind.MUTE)
        ).values("target_id")
        blocked_by = UserControl.objects.filter(target=request.user, kind=UserControl.Kind.BLOCK).values("owner_id")
        msgs = msgs.exclude(sender_id__in=hidden).exclude(sender_id__in=blocked_by)
    if request.user.read_receipts:
        for msg in msgs.exclude(sender=request.user):
            MessageReceipt.objects.filter(message=msg, user=request.user).update(state=MessageReceipt.State.READ)
    msgs = msgs.annotate(read_count=Count("receipts", filter=Q(receipts__state=MessageReceipt.State.READ)))
    return render(request, "hub/conversation.html", {"conversation": conversation, "members": [m.user for m in members], "mine": mine,
        "msgs": msgs, "can_moderate": request.user.role in (CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN),
        "pending_acceptance": not is_channel and not conversation.is_public and any(m.user_id != request.user.pk and m.state != ConversationMember.State.ACCEPTED for m in members),
        "channel_mode": is_channel,
        "revealed_message_ids": revealed_public_message_ids(request)})


@login_required
def public_chat(request):
    conversation = Conversation.objects.filter(is_public=True).first() or Conversation.objects.create(title="Public campus chat", is_public=True)
    ConversationMember.objects.get_or_create(conversation=conversation, user=request.user)
    if request.method == "POST" and request.POST.get("body", "").strip():
        msg = Message.objects.create(conversation=conversation, sender=request.user, body=request.POST["body"].strip()[:4000], anonymous_to_peers=bool(request.POST.get("anonymous")))
        for member in conversation.participants.exclude(user=request.user):
            MessageReceipt.objects.get_or_create(message=msg, user=member.user)
        return redirect("public-chat")
    hidden = UserControl.objects.filter(owner=request.user, kind__in=(UserControl.Kind.BLOCK, UserControl.Kind.MUTE)).values("target_id")
    blocked_by = UserControl.objects.filter(target=request.user, kind=UserControl.Kind.BLOCK).values("owner_id")
    msgs = conversation.messages.exclude(sender_id__in=hidden).exclude(sender_id__in=blocked_by).select_related("sender").prefetch_related("receipts").annotate(read_count=Count("receipts", filter=Q(receipts__state=MessageReceipt.State.READ)))
    return render(request, "hub/conversation.html", {"conversation": conversation, "members": conversation.members.all(), "mine": None,
        "msgs": msgs, "can_moderate": request.user.role in (CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN), "pending_acceptance": False,
        "revealed_message_ids": revealed_public_message_ids(request)})


def revealed_public_message_ids(request):
    if request.user.role not in (CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN):
        return []
    stored = request.session.get("revealed_public_messages", {})
    if not isinstance(stored, dict):
        return []
    ids = stored.get(str(request.user.pk), [])
    if not isinstance(ids, list):
        return []
    return [message_id for message_id in ids if type(message_id) is int and message_id > 0]


@roles(CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN)
def reveal_public_message(request, pk):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    message = get_object_or_404(
        Message.objects.select_related("sender", "conversation").filter(
            conversation__is_public=True,
            conversation__members=request.user,
            anonymous_to_peers=True,
        ),
        pk=pk,
    )
    reason = request.POST.get("reason", "").strip()
    if len(reason) < 10:
        messages.error(request, "Enter an audit reason of at least 10 characters.")
        return redirect("public-chat")
    AuditLog.objects.create(
        actor=request.user,
        target_user=message.sender,
        action="PUBLIC_MESSAGE_IDENTITY_REVEALED",
        entity_type="message",
        entity_id=str(message.pk),
        reason=reason[:2000],
    )
    stored = request.session.get("revealed_public_messages", {})
    if not isinstance(stored, dict):
        stored = {}
    user_key = str(request.user.pk)
    ids = stored.get(user_key, [])
    if not isinstance(ids, list):
        ids = []
    ids = [message_id for message_id in ids if type(message_id) is int and message_id > 0]
    if message.pk not in ids:
        ids.append(message.pk)
    stored[user_key] = ids[-100:]
    request.session["revealed_public_messages"] = stored
    return redirect("public-chat")


@login_required
def friendships(request):
    connected_ids = Friendship.objects.filter(
        Q(requester=request.user) | Q(recipient=request.user),
        state__in=(Friendship.State.ACCEPTED, Friendship.State.PENDING),
    ).values_list("requester_id", "recipient_id")
    excluded_ids = {request.user.pk}
    for requester_id, recipient_id in connected_ids:
        excluded_ids.update((requester_id, recipient_id))
    return render(request, "hub/friendships.html", {
        "incoming": request.user.friend_requests_received.filter(state=Friendship.State.PENDING).select_related("requester"),
        "outgoing": request.user.friend_requests_sent.filter(state=Friendship.State.PENDING).select_related("recipient"),
        "friends": Friendship.objects.filter(Q(requester=request.user) | Q(recipient=request.user), state=Friendship.State.ACCEPTED).select_related("requester", "recipient"),
        "discover_users": CampusUser.objects.filter(is_active=True, deactivated_at__isnull=True).exclude(pk__in=excluded_ids).order_by("display_name", "username")[:12],
    })


@login_required
def friend_request(request):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    target = User.objects.filter(username=request.POST.get("username", "").strip(), is_active=True).first()
    if not target or target.pk == request.user.pk or controls_block_interaction(request.user, target):
        messages.error(request, "That friend request cannot be sent.")
    else:
        existing = Friendship.objects.filter(Q(requester=request.user, recipient=target) | Q(requester=target, recipient=request.user)).first()
        if existing and existing.state == Friendship.State.ACCEPTED:
            messages.info(request, "You are already connected.")
        elif existing and existing.requester_id == target.pk and existing.state == Friendship.State.PENDING:
            existing.state = Friendship.State.ACCEPTED
            existing.save(update_fields=["state"])
            messages.success(request, "Friend request accepted.")
        else:
            Friendship.objects.update_or_create(requester=request.user, recipient=target, defaults={"state": Friendship.State.PENDING})
            create_notification(target, "New friend request", request.user.display_name or request.user.username, "FRIEND", reverse("friendships"), actor=request.user)
    return redirect("friendships")


@login_required
def friend_action(request, pk, action):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    friendship = get_object_or_404(Friendship, pk=pk)
    if action in ("accept", "reject") and friendship.recipient_id == request.user.pk and friendship.state == Friendship.State.PENDING:
        friendship.state = Friendship.State.ACCEPTED if action == "accept" else Friendship.State.REJECTED
        friendship.save(update_fields=["state"])
    elif action == "cancel" and friendship.requester_id == request.user.pk and friendship.state == Friendship.State.PENDING:
        friendship.state = Friendship.State.REJECTED
        friendship.save(update_fields=["state"])
    elif action == "remove" and request.user.pk in (friendship.requester_id, friendship.recipient_id) and friendship.state == Friendship.State.ACCEPTED:
        friendship.delete()
    else:
        return HttpResponseForbidden()
    return redirect("friendships")


@login_required
def privacy_controls(request):
    if request.method == "POST":
        target = User.objects.filter(username=request.POST.get("username", "").strip()).exclude(pk=request.user.pk).first()
        kind = request.POST.get("kind", "")
        if target and kind in UserControl.Kind.values:
            control, created = UserControl.objects.get_or_create(owner=request.user, target=target, kind=kind)
            if not created:
                control.delete()
            messages.success(request, f"{kind.title()} setting {'enabled' if created else 'removed'}.")
        else:
            messages.error(request, "Choose a valid demo username and control.")
        return redirect("privacy-controls")
    return render(request, "hub/privacy_controls.html", {"controls": request.user.controls_set.select_related("target").order_by("kind", "target__username")})


@login_required
def profile(request, username=None):
    person = get_object_or_404(User, username=username or request.user.username)
    if person != request.user and not person.profile_public:
        return HttpResponseForbidden("This profile is private.")
    own = person == request.user
    show_activity = own or person.show_activity
    activity = person.activity_events.all() if own else person.activity_events.filter(is_public=True)
    if not show_activity:
        activity = ActivityEvent.objects.none()
    online = bool(person.show_presence and person.online_at and person.online_at >= timezone.now() - timedelta(minutes=5))
    return render(request, "hub/profile.html", {"profile_user": person, "own": own, "activity": activity[:20], "show_activity": show_activity,
        "is_online": online, "approved_video_avatar": person.video_avatar_url if person.video_avatar_approved else ""})


@login_required
def settings_page(request):
    form = ProfileSettingsForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        preferences = user.dashboard_preferences
        preferences = dict(preferences) if isinstance(preferences, dict) else {}
        preferences["background_style"] = form.cleaned_data.get("background_style") or preferences.get("background_style", "aurora")
        preferences["interface_density"] = form.cleaned_data.get("interface_density") or preferences.get("interface_density", "comfortable")
        preferences["notification_categories"] = {
            "social": form.cleaned_data["notify_social_updates"],
            "events": form.cleaned_data["notify_event_updates"],
            "support": form.cleaned_data["notify_support_updates"],
        }
        user.dashboard_preferences = preferences
        user.save()
        messages.success(request, "Settings saved.")
        return redirect("settings")
    return render(request, "hub/settings.html", {"form": form})


@login_required
def notification_list(request):
    if request.method == "POST":
        request.user.notifications.filter(is_read=False).update(is_read=True)
    return render(request, "hub/notifications.html", {"items": request.user.notifications.all()})


@login_required
def notification_mark_read(request, pk):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    notification = get_object_or_404(request.user.notifications, pk=pk)
    if not notification.is_read:
        notification.is_read = True
        notification.save(update_fields=["is_read"])
    return redirect("notifications")


@roles(CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN, CampusUser.Role.DEPARTMENT_STAFF, CampusUser.Role.GUARD)
def staff_console(request):
    role = request.user.role
    context = {"counts": {}, "tickets": [], "reports": [], "show_global_ops": False}
    if role == CampusUser.Role.ADMIN:
        context.update({"counts": {"users": User.objects.count(), "departments": Department.objects.count(),
            "active users": User.objects.filter(is_active=True, deactivated_at__isnull=True).count(),
            "active departments": Department.objects.filter(active=True, status=Department.Status.ACTIVE).count(),
            "open tickets": SupportTicket.objects.exclude(status__in=[SupportTicket.Status.RESOLVED, SupportTicket.Status.CLOSED]).count(),
            "open reports": Report.objects.filter(status=Report.Status.OPEN).count(),
            "pending eligibility": User.objects.filter(eligibility_status="PENDING").count()},
            "tickets": SupportTicket.objects.order_by("-created_at")[:8], "reports": Report.objects.order_by("-created_at")[:8], "show_global_ops": True})
    elif role == CampusUser.Role.VICE_ADMIN:
        context.update({"counts": {"departments": Department.objects.count(),
            "active departments": Department.objects.filter(active=True, status=Department.Status.ACTIVE).count(),
            "open tickets": SupportTicket.objects.exclude(status__in=[SupportTicket.Status.RESOLVED, SupportTicket.Status.CLOSED]).count(),
            "open reports": Report.objects.filter(status=Report.Status.OPEN).count(),
            "audit actions": AuditLog.objects.count(),
            "pending eligibility": User.objects.filter(eligibility_status="PENDING").count()},
            "reports": Report.objects.order_by("-created_at")[:8], "show_global_ops": True})
    elif role == CampusUser.Role.DEPARTMENT_STAFF:
        ids = request.user.managed_departments.values_list("pk", flat=True)
        context["counts"] = {"your departments": request.user.managed_departments.count(), "your announcements": Announcement.objects.filter(author=request.user).count(),
            "your department requests": SupportTicket.objects.filter(department_id__in=ids).exclude(status__in=[SupportTicket.Status.RESOLVED, SupportTicket.Status.CLOSED]).count()}
        context["tickets"] = SupportTicket.objects.filter(department_id__in=ids).select_related("owner", "department").order_by("-created_at")[:30]
    else:
        context["counts"] = {"active passes": VisitorPass.objects.filter(status=VisitorPass.Status.ACTIVE).count(),
            "navigation requests": NavigationRequest.objects.filter(status=NavigationRequest.Status.SUBMITTED).count(),
            "today's visitor logs": VisitorLog.objects.filter(recorded_at__date=timezone.localdate()).count()}
    if role in (CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN):
        today = timezone.localdate()
        first_day = today - timedelta(days=6)
        audit_rows = AuditLog.objects.filter(created_at__date__gte=first_day, created_at__date__lte=today).annotate(
            day=TruncDate("created_at")
        ).values("day").annotate(total=Count("pk"))
        report_rows = Report.objects.filter(created_at__date__gte=first_day, created_at__date__lte=today).annotate(
            day=TruncDate("created_at")
        ).values("day").annotate(total=Count("pk"))
        audits_by_day = {row["day"]: row["total"] for row in audit_rows}
        reports_by_day = {row["day"]: row["total"] for row in report_rows}
        daily_totals = [
            (day, audits_by_day.get(day, 0), reports_by_day.get(day, 0))
            for day in (first_day + timedelta(days=offset) for offset in range(7))
        ]
        peak = max((audit_count + report_count for _, audit_count, report_count in daily_totals), default=0)
        context["operations_trend"] = [
            {
                "day": day,
                "audit_count": audit_count,
                "report_count": report_count,
                "percent": round(100 * (audit_count + report_count) / peak) if peak else 0,
            }
            for day, audit_count, report_count in daily_totals
        ]
    return render(request, "hub/staff.html", context)


@roles(CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN)
def department_create(request):
    form = DepartmentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        department = form.save(commit=False)
        base = department.slug or slugify(department.name) or "department"
        candidate, i = base, 2
        while Department.objects.filter(slug=candidate).exists():
            candidate, i = f"{base}-{i}", i + 1
        department.slug = candidate
        department.save()
        AuditLog.objects.create(actor=request.user, action="DEPARTMENT_CREATED", entity_type="department", entity_id=str(department.pk))
        messages.success(request, "Department created.")
        return redirect("department-detail", slug=department.slug)
    return render(request, "hub/form.html", {"title": "Create department", "form": form})


@roles(CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN)
def department_manage(request, pk=None):
    department = get_object_or_404(Department, pk=pk) if pk is not None else None
    form = DepartmentForm(request.POST or None, instance=department)
    if request.method == "POST" and form.is_valid():
        saved = form.save(commit=False)
        if not saved.slug:
            base = slugify(saved.name) or "department"
            candidate, suffix = base, 2
            while Department.objects.filter(slug=candidate).exclude(pk=saved.pk).exists():
                candidate, suffix = f"{base}-{suffix}", suffix + 1
            saved.slug = candidate
        saved.save()
        AuditLog.objects.create(actor=request.user, action="DEPARTMENT_UPDATED" if department else "DEPARTMENT_CREATED", entity_type="department", entity_id=str(saved.pk))
        messages.success(request, "Department settings saved.")
        return redirect("department-manage")
    return render(request, "hub/manage_departments.html", {"form": form if department else None, "departments": Department.objects.order_by("name"), "editing": department})


@roles(CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN)
def department_staff_manage(request, pk):
    department = get_object_or_404(Department, pk=pk)
    form = DepartmentStaffAssignmentForm(request.POST or None)
    if request.method == "POST" and request.POST.get("remove_assignment"):
        assignment = get_object_or_404(DepartmentStaff, pk=request.POST["remove_assignment"], department=department)
        assignment.delete()
        AuditLog.objects.create(actor=request.user, action="DEPARTMENT_STAFF_REMOVED", entity_type="department", entity_id=str(department.pk))
        return redirect("department-staff-manage", pk=department.pk)
    if request.method == "POST" and form.is_valid():
        assigned = form.cleaned_data["user"]
        assignment, created = DepartmentStaff.objects.update_or_create(department=department, user=assigned, defaults={"can_publish": form.cleaned_data["can_publish"], "can_manage_community": form.cleaned_data["can_manage_community"], "assigned_by": request.user})
        AuditLog.objects.create(actor=request.user, target_user=assigned, action="DEPARTMENT_STAFF_ASSIGNED" if created else "DEPARTMENT_STAFF_UPDATED", entity_type="department", entity_id=str(department.pk))
        return redirect("department-staff-manage", pk=department.pk)
    return render(request, "hub/department_staff.html", {"department": department, "form": form, "assignments": department.staff_assignments.select_related("user", "assigned_by").order_by("user__username")})


@roles(CampusUser.Role.ADMIN)
def group_manage(request, pk=None):
    group = get_object_or_404(CampusGroup, pk=pk) if pk is not None else None
    saving_members = request.method == "POST" and "save_members" in request.POST
    form = CampusGroupForm(request.POST if request.method == "POST" and not saving_members else None, instance=group)
    member_form = GroupMembershipForm(request.POST if saving_members else None, group=group)
    if request.method == "POST" and not saving_members and form.is_valid():
        saved = form.save(commit=False)
        if not saved.pk:
            saved.created_by = request.user
        saved.save()
        AuditLog.objects.create(actor=request.user, action="GROUP_UPDATED" if group else "GROUP_CREATED", entity_type="campus_group", entity_id=str(saved.pk))
        return redirect("group-manage-detail", pk=saved.pk)
    if saving_members and group and member_form.is_valid():
        selected = list(member_form.cleaned_data["members"])
        with transaction.atomic():
            GroupMembership.objects.filter(group=group).exclude(user__in=selected).delete()
            for member in selected:
                GroupMembership.objects.update_or_create(group=group, user=member, defaults={"assigned_by": request.user})
        AuditLog.objects.create(actor=request.user, action="GROUP_MEMBERS_UPDATED", entity_type="campus_group", entity_id=str(group.pk), details={"member_count": len(selected)})
        return redirect("group-manage-detail", pk=group.pk)
    return render(request, "hub/manage_groups.html", {"group": group, "form": form, "member_form": member_form if group else None, "groups": CampusGroup.objects.order_by("name")})


@roles(CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN)
def official_channel_manage(request, pk=None):
    channel = get_object_or_404(OfficialChannel, pk=pk) if pk is not None else None
    form = OfficialChannelForm(request.POST or None, instance=channel)
    if request.method == "POST" and form.is_valid():
        saved = form.save()
        AuditLog.objects.create(actor=request.user, action="OFFICIAL_CHANNEL_UPDATED" if channel else "OFFICIAL_CHANNEL_CREATED", entity_type="official_channel", entity_id=str(saved.pk))
        messages.success(request, "Official channel settings saved.")
        return redirect("official-channel-manage")
    return render(request, "hub/manage_official_channels.html", {"form": form, "editing": channel, "channels": OfficialChannel.objects.select_related("department").order_by("department__name", "name")})


@login_required
def community_manage(request, pk=None):
    if request.user.role not in (CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN, CampusUser.Role.DEPARTMENT_STAFF):
        return HttpResponseForbidden()
    community = get_object_or_404(Community, pk=pk) if pk is not None else None
    if community and not can_manage_community(request.user, community):
        return HttpResponseForbidden()
    form = CommunityForm(request.POST or None, instance=community, user=request.user)
    if request.method == "POST" and form.is_valid():
        saved = form.save(commit=False)
        if not saved.pk:
            saved.created_by = request.user
        saved.save()
        AuditLog.objects.create(actor=request.user, action="COMMUNITY_UPDATED" if community else "COMMUNITY_CREATED", entity_type="community", entity_id=str(saved.pk))
        return redirect("community-manage-detail", pk=saved.pk)
    if request.user.role in (CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN):
        communities = Community.objects.select_related("department", "group").order_by("name")
    else:
        communities = Community.objects.filter(department__staff_assignments__user=request.user, department__staff_assignments__can_manage_community=True, department__active=True, department__status=Department.Status.ACTIVE).select_related("department", "group").distinct()
    return render(request, "hub/manage_communities.html", {"form": form, "editing": community, "communities": communities})


@login_required
def community_channels_manage(request, pk, channel_pk=None):
    community = get_object_or_404(Community, pk=pk)
    if not can_manage_community(request.user, community):
        return HttpResponseForbidden()
    channel = get_object_or_404(CommunityChannel, pk=channel_pk, community=community) if channel_pk else None
    form = CommunityChannelForm(request.POST or None, instance=channel, community=community)
    if request.method == "POST" and form.is_valid():
        saved = form.save(commit=False)
        saved.community = community
        saved.save()
        AuditLog.objects.create(actor=request.user, action="COMMUNITY_SECTION_UPDATED" if channel else "COMMUNITY_SECTION_CREATED", entity_type="community", entity_id=str(community.pk), details={"section_id": saved.pk})
        return redirect("community-channels-manage", pk=community.pk)
    return render(request, "hub/manage_community_channels.html", {"community": community, "form": form, "editing": channel, "channels": community.channels.order_by("sort_order", "name")})


@roles(CampusUser.Role.ADMIN)
def account_manage(request, pk=None):
    if pk is None:
        return render(request, "hub/staff.html", {"form": None, "password_form": None, "accounts": User.objects.order_by("username")[:40], "counts": {}})
    target = get_object_or_404(User, pk=pk)
    old_balance = target.credit_balance
    resetting = request.method == "POST" and "reset_password" in request.POST
    password_form = SetPasswordForm(target, request.POST if resetting else None)
    form = StaffAccountForm(request.POST if request.method == "POST" and not resetting else None, instance=target)
    if resetting and password_form.is_valid():
        with transaction.atomic():
            target = password_form.save()
            recovery_ticket = target.tickets.filter(ticket_type=SupportTicket.Type.RECOVERY, status__in=[SupportTicket.Status.SUBMITTED, SupportTicket.Status.WAITING, SupportTicket.Status.IN_PROGRESS]).order_by("-created_at").first()
            if recovery_ticket:
                recovery_ticket.status = SupportTicket.Status.RESOLVED
                recovery_ticket.reviewer = request.user
                recovery_ticket.response = "Password reset completed by an administrator."
                recovery_ticket.save(update_fields=["status", "reviewer", "response", "updated_at"])
            AuditLog.objects.create(actor=request.user, target_user=target, action="ACCOUNT_PASSWORD_RESET", entity_type="user", entity_id=str(target.pk))
        messages.success(request, "Password updated; the password itself is not shown or logged.")
        return redirect("account-manage-detail", pk=target.pk)
    if request.method == "POST" and not resetting and form.is_valid():
        if target.pk == request.user.pk and not form.cleaned_data["is_active"]:
            form.add_error("is_active", "You cannot deactivate your own admin account.")
        else:
            new_balance = form.cleaned_data["credit_balance"]
            with transaction.atomic():
                target = form.save()
                delta = new_balance - old_balance
                if delta:
                    CreditTransaction.objects.create(user=target, actor=request.user, amount=delta, reason=form.cleaned_data["credit_reason"].strip(), category="STAFF_ADJUSTMENT")
                AuditLog.objects.create(actor=request.user, target_user=target, action="ACCOUNT_UPDATED", entity_type="user", entity_id=str(target.pk), details={"credit_delta": delta})
            messages.success(request, "Account updated and the change recorded.")
            return redirect("account-manage")
    return render(request, "hub/staff.html", {"form": form, "password_form": password_form, "accounts": [target], "counts": {}})


@login_required
def review_ticket(request, pk):
    ticket = get_object_or_404(SupportTicket, pk=pk)
    if request.user.role == CampusUser.Role.DEPARTMENT_STAFF:
        assigned = ticket.department_id and DepartmentStaff.objects.filter(user=request.user, department_id=ticket.department_id).exists()
        if not assigned:
            return HttpResponseForbidden("This ticket is not assigned to your department.")
    elif request.user.role not in (CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN):
        return HttpResponseForbidden("Staff access required.")
    if ticket.ticket_type == SupportTicket.Type.RECOVERY and request.user.role != CampusUser.Role.ADMIN:
        return HttpResponseForbidden("Password recovery requests are admin-only.")
    form = TicketReviewForm(request.POST or None, instance=ticket)
    if request.method == "POST" and form.is_valid():
        before = ticket.response
        ticket = form.save(commit=False)
        ticket.reviewer = request.user
        ticket.save()
        if ticket.response and ticket.response != before:
            TicketMessage.objects.create(ticket=ticket, sender=request.user, body=ticket.response, is_internal=False)
        create_notification(ticket.owner, "Support ticket updated", ticket.response or ticket.get_status_display(), "TICKET", reverse("ticket-detail", args=[ticket.pk]))
        AuditLog.objects.create(actor=request.user, target_user=ticket.owner, action="TICKET_REVIEWED", entity_type="ticket", entity_id=str(ticket.pk))
        return redirect("staff-console")
    return render(request, "hub/form.html", {"title": "Review ticket", "form": form})


@roles(CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN)
def map_editor(request):
    form = BuildingForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        building = form.save()
        AuditLog.objects.create(actor=request.user, action="BUILDING_CREATED", entity_type="building", entity_id=str(building.pk))
        return redirect("map-editor")
    return render(request, "hub/map.html", {"buildings": Building.objects.prefetch_related("floors"), "form": form})


def campus_map(request):
    return render(request, "hub/map.html", {"buildings": Building.objects.filter(active=True).prefetch_related("floors")})


def under_construction(request):
    return render(request, "hub/under_construction.html")


@login_required
def eligibility_status(request):
    if request.user.eligibility_status == "APPROVED" and not request.user.deactivated_at:
        return redirect("dashboard")
    return render(request, "hub/eligibility_status.html", {"account": request.user})


@roles(CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN)
def eligibility_queue(request):
    return render(request, "hub/eligibility_queue.html", {"pending_accounts": User.objects.filter(eligibility_status="PENDING").order_by("date_joined")})


@roles(CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN)
def eligibility_review(request, pk):
    target = get_object_or_404(User, pk=pk)
    form = EligibilityReviewForm(request.POST or None, instance=target)
    if request.method == "POST" and form.is_valid():
        target = form.save(commit=False)
        target.eligibility_reviewed_at = timezone.now()
        target.save(update_fields=["eligibility_status", "eligibility_reviewed_at"])
        AuditLog.objects.create(actor=request.user, target_user=target, action="ELIGIBILITY_REVIEWED", entity_type="user", entity_id=str(target.pk), details={"status": target.eligibility_status})
        create_notification(target, "Account eligibility reviewed", target.get_eligibility_status_display(), "ELIGIBILITY", reverse("eligibility-status"))
        return redirect("eligibility-queue")
    return render(request, "hub/form.html", {"title": "Review demo account", "form": form, "target": target})


@login_required
def deactivate_account(request):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    if request.user.role == CampusUser.Role.ADMIN:
        messages.error(request, "The administrator account cannot deactivate itself here.")
        return redirect("settings")
    request.user.deactivated_at = timezone.now()
    request.user.save(update_fields=["deactivated_at"])
    AuditLog.objects.create(actor=request.user, target_user=request.user, action="ACCOUNT_DEACTIVATED", entity_type="user", entity_id=str(request.user.pk))
    return redirect("account-reactivate")


@login_required
def reactivate_account(request):
    if request.method == "POST":
        request.user.deactivated_at = None
        request.user.save(update_fields=["deactivated_at"])
        AuditLog.objects.create(actor=request.user, target_user=request.user, action="ACCOUNT_REACTIVATED", entity_type="user", entity_id=str(request.user.pk))
        return redirect("dashboard")
    return render(request, "hub/reactivate.html")


@login_required
def video_avatar_request(request):
    form = VideoAvatarRequestForm(request.POST or None, initial={"video_avatar_url": request.user.video_avatar_url})
    if request.method == "POST" and form.is_valid():
        request.user.video_avatar_url = form.cleaned_data["video_avatar_url"]
        request.user.video_avatar_approved = False
        request.user.save(update_fields=["video_avatar_url", "video_avatar_approved"])
        for admin in User.objects.filter(role=CampusUser.Role.ADMIN, is_active=True):
            create_notification(admin, "Video avatar awaiting review", request.user.username, "MEDIA_REVIEW", reverse("video-avatar-queue"))
        messages.success(request, "Submitted for review; the avatar remains hidden until approved.")
        return redirect("profile")
    return render(request, "hub/form.html", {"title": "Request a demo video avatar", "form": form})


@roles(CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN)
def video_avatar_queue(request):
    return render(request, "hub/video_avatar_queue.html", {"candidates": User.objects.exclude(video_avatar_url="").order_by("username")})


@roles(CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN)
def video_avatar_review(request, pk, action):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    if action not in {"approve", "reject"}:
        raise Http404
    target = get_object_or_404(User, pk=pk)
    target.video_avatar_approved = action == "approve"
    if action == "reject":
        target.video_avatar_url = ""
    target.save(update_fields=["video_avatar_approved", "video_avatar_url"])
    AuditLog.objects.create(actor=request.user, target_user=target, action=f"VIDEO_AVATAR_{action.upper()}", entity_type="user", entity_id=str(target.pk))
    create_notification(target, "Video avatar review complete", action.title(), "MEDIA_REVIEW", reverse("profile"))
    return redirect("video-avatar-queue")


@login_required
def report_queue(request):
    if request.user.role not in (CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN):
        return HttpResponseForbidden()
    return render(request, "hub/report_queue.html", {"reports": Report.objects.select_related("reviewer").order_by("status", "created_at")})


@roles(CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN)
def report_review(request, pk):
    report = get_object_or_404(Report, pk=pk)
    form = ReportReviewForm(request.POST or None, instance=report)
    if request.method == "POST" and form.is_valid():
        report = form.save(commit=False)
        report.reviewer, report.reviewed_at = request.user, timezone.now()
        report.save()
        AuditLog.objects.create(actor=request.user, action="REPORT_REVIEWED", entity_type="report", entity_id=str(report.pk), details={"status": report.status})
        return redirect("report-queue")
    return render(request, "hub/report_review.html", {"report": report, "form": form})


@roles(CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN)
def report_reveal(request, pk):
    report = get_object_or_404(Report.objects.select_related("reporter"), pk=pk)
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    reason = request.POST.get("reason", "").strip()
    if len(reason) < 10:
        messages.error(request, "Enter an audit reason of at least 10 characters.")
        return redirect("report-review", pk=pk)
    AuditLog.objects.create(actor=request.user, target_user=report.reporter, action="REPORTER_IDENTITY_REVEALED", entity_type="report", entity_id=str(report.pk), reason=reason)
    return render(request, "hub/report_reveal.html", {"report": report, "reason": reason})


@roles(CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN)
def audit_log(request):
    if request.method != "GET":
        return HttpResponseNotAllowed(["GET"])

    actions = list(AuditLog.objects.order_by("action").values_list("action", flat=True).distinct())
    entity_types = list(AuditLog.objects.order_by("entity_type").values_list("entity_type", flat=True).distinct())
    actors = User.objects.filter(audit_actions__isnull=False).distinct().order_by("username")
    selected_action = request.GET.get("action", "").strip()[:80]
    selected_entity_type = request.GET.get("entity_type", "").strip()[:60]
    selected_actor = request.GET.get("actor", "").strip()[:150]
    if selected_action not in actions:
        selected_action = ""
    if selected_entity_type not in entity_types:
        selected_entity_type = ""
    if not actors.filter(username=selected_actor).exists():
        selected_actor = ""

    entries = AuditLog.objects.select_related("actor").defer(
        "target_user", "reason", "details"
    ).order_by("-created_at", "-pk")
    if selected_action:
        entries = entries.filter(action=selected_action)
    if selected_entity_type:
        entries = entries.filter(entity_type=selected_entity_type)
    if selected_actor:
        entries = entries.filter(actor__username=selected_actor)

    page_obj = Paginator(entries, 50).get_page(request.GET.get("page"))
    for entry in page_obj.object_list:
        entry.actor_name = (entry.actor.display_name or entry.actor.username) if entry.actor_id else "System"
        entry.action_label = entry.action.replace("_", " ").title()
        entry.entity_label = entry.entity_type.replace("_", " ").title()

    return render(request, "hub/audit_log.html", {
        "page_obj": page_obj,
        "actions": actions,
        "entity_types": entity_types,
        "actors": actors,
        "selected_action": selected_action,
        "selected_entity_type": selected_entity_type,
        "selected_actor": selected_actor,
    })


@roles(CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN)
def credit_console(request):
    policy_key = request.POST.get("action_key", "") if request.method == "POST" else request.GET.get("policy", "")
    existing = CreditPolicy.objects.filter(action_key=policy_key).first() if policy_key else None
    form = CreditPolicyForm(request.POST or None, instance=existing)
    if request.method == "POST" and "save_policy" in request.POST and form.is_valid():
        policy = form.save()
        AuditLog.objects.create(actor=request.user, action="CREDIT_POLICY_UPDATED", entity_type="credit_policy", entity_id=policy.action_key)
        return redirect("credit-console")
    return render(request, "hub/credit_console.html", {"form": form, "policies": CreditPolicy.objects.order_by("action_key"),
        "appeals": CreditAppeal.objects.select_related("user", "transaction").order_by("status", "created_at"),
        "transactions": CreditTransaction.objects.select_related("user", "actor").order_by("-created_at")[:60]})


@login_required
def credit_appeal(request):
    form = CreditAppealForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        appeal = form.save(commit=False)
        appeal.user = request.user
        appeal.save()
        messages.success(request, "Credit appeal submitted for review.")
        return redirect("credit-console") if request.user.role in (CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN) else redirect("credit-appeal")
    return render(request, "hub/form.html", {"title": "Appeal a credit transaction", "form": form})


@roles(CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN)
def credit_appeal_review(request, pk, action):
    if request.method != "POST" or action not in {"approve", "deny"}:
        return HttpResponseNotAllowed(["POST"])
    appeal = get_object_or_404(CreditAppeal.objects.select_related("transaction", "user"), pk=pk)
    if appeal.status != CreditAppeal.Status.OPEN:
        messages.error(request, "This appeal has already been reviewed.")
        return redirect("credit-console")
    with transaction.atomic():
        appeal.status = CreditAppeal.Status.APPROVED if action == "approve" else CreditAppeal.Status.DENIED
        appeal.reviewer, appeal.reviewed_at = request.user, timezone.now()
        appeal.resolution = request.POST.get("resolution", "")[:2000]
        appeal.save()
        if action == "approve":
            reversal = -appeal.transaction.amount
            appeal.user.credit_balance += reversal
            appeal.user.save(update_fields=["credit_balance"])
            CreditTransaction.objects.create(user=appeal.user, actor=request.user, amount=reversal, reason=f"Reversal for appealed transaction #{appeal.transaction_id}", category="APPEAL_REVERSAL")
        AuditLog.objects.create(actor=request.user, target_user=appeal.user, action=f"CREDIT_APPEAL_{action.upper()}", entity_type="credit_appeal", entity_id=str(appeal.pk), reason=appeal.resolution)
    create_notification(appeal.user, "Credit appeal reviewed", appeal.get_status_display(), "CREDIT", reverse("credit-appeal"))
    return redirect("credit-console")


@roles(CampusUser.Role.GUARD, CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN)
def visitor_desk(request):
    now = timezone.now()
    VisitorPass.objects.filter(status__in=[VisitorPass.Status.ACTIVE, VisitorPass.Status.RENEWED], expires_at__lte=now).update(status=VisitorPass.Status.EXPIRED)
    form = VisitorPassForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        visitor = User.objects.create_user(username="visitor-" + uuid.uuid4().hex[:8], password=uuid.uuid4().hex,
            display_name=form.cleaned_data["visitor_name"].strip(), role=CampusUser.Role.VISITOR, program="Visitor")
        vp = VisitorPass.objects.create(visitor=visitor, issuer=request.user, purpose=form.cleaned_data["purpose"],
            destination=form.cleaned_data["destination"], expires_at=now + timedelta(hours=form.cleaned_data["expires_hours"]))
        AuditLog.objects.create(actor=request.user, target_user=visitor, action="VISITOR_PASS_ISSUED", entity_type="visitor_pass", entity_id=str(vp.pk))
        messages.success(request, f"Temporary pass issued: {vp.pass_code}. Give this private code to the visitor for self-service at /visitor/passes/; treat it like a password.")
        return redirect("visitor-desk")
    return render(request, "hub/visitor.html", {"form": form,
        "passes": VisitorPass.objects.select_related("visitor", "issuer").order_by("-issued_at")[:30],
        "requests": NavigationRequest.objects.select_related("visitor").order_by("-created_at")[:30]})


@roles(CampusUser.Role.GUARD, CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN)
def visitor_action(request, pk, action):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    if action not in {"TIME_IN", "TIME_OUT"}:
        return HttpResponseForbidden()
    with transaction.atomic():
        vp = get_object_or_404(VisitorPass.objects.select_for_update(), pk=pk)
        now = timezone.now()
        if vp.expires_at <= now:
            if vp.status in (VisitorPass.Status.ACTIVE, VisitorPass.Status.RENEWED):
                vp.status = VisitorPass.Status.EXPIRED
                vp.save(update_fields=["status"])
            messages.error(request, "This visitor pass has expired.")
            return redirect("visitor-desk")
        if vp.status not in (VisitorPass.Status.ACTIVE, VisitorPass.Status.RENEWED):
            messages.error(request, "This visitor pass is not active.")
            return redirect("visitor-desk")
        last = vp.logs.order_by("-recorded_at").first()
        if action == "TIME_IN" and last and last.action == "TIME_IN":
            messages.error(request, "This pass is already checked in.")
            return redirect("visitor-desk")
        if action == "TIME_OUT" and (not last or last.action != "TIME_IN"):
            messages.error(request, "Record a time-in before time-out.")
            return redirect("visitor-desk")
        VisitorLog.objects.create(visitor_pass=vp, action=action, recorded_by=request.user)
        AuditLog.objects.create(actor=request.user, target_user=vp.visitor, action=f"VISITOR_{action}", entity_type="visitor_pass", entity_id=str(vp.pk))
    return redirect("visitor-desk")


def visitor_request(request):
    code = (request.GET.get("code") or request.POST.get("pass_code", "")).strip().upper()
    vp = VisitorPass.objects.filter(pass_code=code).first() if code else None
    if not vp or vp.status not in (VisitorPass.Status.ACTIVE, VisitorPass.Status.RENEWED) or vp.expires_at <= timezone.now():
        return render(request, "hub/visitor_request.html", {"pass_code": code, "invalid_code": bool(code)})
    form = NavigationRequestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        item.visitor, item.visitor_pass = vp.visitor, vp
        item.save()
        messages.success(request, "Your request was sent to campus staff.")
        return redirect(f"{reverse('visitor-navigation-history')}?code={vp.pass_code}")
    return render(request, "hub/visitor_request.html", {"form": form, "pass_code": vp.pass_code})


def visitor_navigation_history(request):
    code = request.GET.get("code", "").strip().upper()
    vp = VisitorPass.objects.filter(pass_code=code).first() if code else None
    if not vp:
        return render(request, "hub/navigation_history.html", {"requests": [], "need_pass_code": True})
    return render(request, "hub/navigation_history.html", {"requests": NavigationRequest.objects.filter(visitor_pass=vp).order_by("-created_at"), "pass_code": vp.pass_code})


def visitor_pass_self_service(request):
    code = (request.GET.get("code") or request.POST.get("pass_code", "")).strip().upper()
    vp = VisitorPass.objects.filter(pass_code=code).select_related("visitor", "issuer").first() if code else None
    if not vp:
        return render(request, "hub/visitor_self.html", {"need_pass_code": True, "invalid_code": bool(code)})
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "renew" and vp.status in (VisitorPass.Status.ACTIVE, VisitorPass.Status.RENEWED) and vp.expires_at > timezone.now():
            try:
                hours = min(max(int(request.POST.get("hours", "8")), 1), 72)
            except (TypeError, ValueError):
                hours = 8
            vp.expires_at = max(vp.expires_at, timezone.now()) + timedelta(hours=hours)
            vp.status = VisitorPass.Status.RENEWED
            vp.save(update_fields=["expires_at", "status"])
            AuditLog.objects.create(actor=vp.visitor, target_user=vp.visitor, action="VISITOR_PASS_RENEWED", entity_type="visitor_pass", entity_id=str(vp.pk))
        elif action == "revoke" and vp.status in (VisitorPass.Status.ACTIVE, VisitorPass.Status.RENEWED):
            vp.status = VisitorPass.Status.CLOSED
            vp.save(update_fields=["status"])
            AuditLog.objects.create(actor=vp.visitor, target_user=vp.visitor, action="VISITOR_PASS_REVOKED", entity_type="visitor_pass", entity_id=str(vp.pk))
        return redirect(f"{reverse('visitor-pass-self')}?code={vp.pass_code}")
    return render(request, "hub/visitor_self.html", {"visitor_pass": vp, "pass_code": code})


@roles(CampusUser.Role.GUARD, CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN)
def navigation_reply(request, pk):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    item = get_object_or_404(NavigationRequest, pk=pk)
    response = request.POST.get("response", "").strip()[:2000]
    status = request.POST.get("status", NavigationRequest.Status.ROUTED)
    if status not in (NavigationRequest.Status.ROUTED, NavigationRequest.Status.COMPLETED, NavigationRequest.Status.CANCELLED):
        return HttpResponseForbidden()
    item.response, item.status, item.handled_by = response, status, request.user
    item.save(update_fields=["response", "status", "handled_by"])
    create_notification(item.visitor, "Navigation request updated", response or item.get_status_display(), "NAVIGATION", reverse("visitor-navigation-history"))
    AuditLog.objects.create(actor=request.user, target_user=item.visitor, action="NAVIGATION_REQUEST_REPLIED", entity_type="navigation_request", entity_id=str(item.pk))
    return redirect("visitor-desk")


@roles(CampusUser.Role.ADMIN, CampusUser.Role.VICE_ADMIN)
def building_manage(request, pk=None):
    building = get_object_or_404(Building, pk=pk) if pk else None
    floor = get_object_or_404(building.floors, pk=request.GET.get("floor")) if building and request.GET.get("floor") else None
    building_form = BuildingForm(request.POST if request.method == "POST" and "save_building" in request.POST else None, instance=building)
    floor_form = FloorPlanForm(request.POST if request.method == "POST" and "save_floor" in request.POST else None, instance=floor)
    if request.method == "POST" and "save_building" in request.POST and building_form.is_valid():
        saved = building_form.save()
        AuditLog.objects.create(actor=request.user, action="BUILDING_UPDATED" if building else "BUILDING_CREATED", entity_type="building", entity_id=str(saved.pk))
        return redirect("building-manage-detail", pk=saved.pk)
    if request.method == "POST" and "save_floor" in request.POST and building and floor_form.is_valid():
        was_existing = floor_form.instance.pk is not None
        floor = floor_form.save(commit=False)
        floor.building = building
        floor.save()
        AuditLog.objects.create(actor=request.user, action="FLOOR_PLAN_UPDATED" if was_existing else "FLOOR_PLAN_CREATED", entity_type="building", entity_id=str(building.pk), details={"floor_id": floor.pk})
        return redirect("building-manage-detail", pk=building.pk)
    return render(request, "hub/building_manage.html", {"building": building, "building_form": building_form, "floor_form": floor_form, "editing_floor": floor, "buildings": Building.objects.prefetch_related("floors").order_by("name")})
