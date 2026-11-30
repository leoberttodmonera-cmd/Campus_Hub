import uuid
import secrets
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


def make_campus_id():
    return f"DEMO-{uuid.uuid4().hex[:8].upper()}"


def make_pass_code():
    return f"PASS-{secrets.token_hex(16).upper()}"


class CampusUser(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = "STUDENT", "Student"
        STAKEHOLDER = "STAKEHOLDER", "Campus stakeholder"
        DEPARTMENT_STAFF = "DEPARTMENT_STAFF", "Department staff"
        GUARD = "GUARD", "Campus guard"
        VISITOR = "VISITOR", "Visitor"
        VICE_ADMIN = "VICE_ADMIN", "Vice admin"
        ADMIN = "ADMIN", "Admin"
    campus_id = models.CharField(max_length=20, unique=True, default=make_campus_id)
    role = models.CharField(max_length=24, choices=Role.choices, default=Role.STUDENT)
    program = models.CharField(max_length=100, blank=True, default="General")
    credit_balance = models.IntegerField(default=0)
    profile_public = models.BooleanField(default=True)
    show_activity = models.BooleanField(default=True)
    show_presence = models.BooleanField(default=True)
    read_receipts = models.BooleanField(default=True)
    theme = models.CharField(max_length=16, default="blue", choices=[("blue", "Technology blue"), ("pink", "Floral pink"), ("yellow", "Sunday yellow")])
    cover_url = models.URLField(blank=True)
    avatar_url = models.URLField(blank=True)
    video_avatar_url = models.URLField(blank=True)
    video_avatar_approved = models.BooleanField(default=False)
    dashboard_preferences = models.JSONField(default=dict, blank=True)
    online_at = models.DateTimeField(null=True, blank=True)
    eligibility_status = models.CharField(
        max_length=12,
        choices=(("PENDING", "Pending review"), ("APPROVED", "Approved"), ("REJECTED", "Rejected")),
        default="APPROVED",
    )
    eligibility_reviewed_at = models.DateTimeField(null=True, blank=True)
    deactivated_at = models.DateTimeField(null=True, blank=True)
    notifications_enabled = models.BooleanField(default=True)
    quiet_hours_start = models.TimeField(null=True, blank=True)
    quiet_hours_end = models.TimeField(null=True, blank=True)

    @property
    def is_campus_staff(self):
        return self.role in {self.Role.ADMIN, self.Role.VICE_ADMIN, self.Role.DEPARTMENT_STAFF, self.Role.GUARD}

    def __str__(self):
        return f"{self.display_name} ({self.campus_id})" if self.display_name else self.username

    display_name = models.CharField(max_length=120, blank=True)


class Department(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        ON_HOLD = "ON_HOLD", "On hold"
        SUSPENDED = "SUSPENDED", "Suspended"
        ARCHIVED = "ARCHIVED", "Archived"
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    category = models.CharField(max_length=80, default="Department")
    description = models.TextField(blank=True)
    public = models.BooleanField(default=True)
    active = models.BooleanField(default=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    email = models.EmailField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    staff = models.ManyToManyField(CampusUser, through="DepartmentStaff", through_fields=("department", "user"), related_name="managed_departments")
    def __str__(self): return self.name


class DepartmentStaff(models.Model):
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name="staff_assignments")
    user = models.ForeignKey(CampusUser, on_delete=models.CASCADE, related_name="department_assignments")
    can_publish = models.BooleanField(default=True)
    can_manage_community = models.BooleanField(default=True)
    assigned_by = models.ForeignKey(CampusUser, null=True, blank=True, on_delete=models.SET_NULL, related_name="staff_assignments_created")
    assigned_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["department", "user"], name="uniq_department_staff")]


class CampusGroup(models.Model):
    name = models.CharField(max_length=120, unique=True)
    group_type = models.CharField(max_length=40, default="PROGRAM")
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(CampusUser, on_delete=models.PROTECT, related_name="groups_created")
    members = models.ManyToManyField(CampusUser, through="GroupMembership", through_fields=("group", "user"), related_name="campus_groups")
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.name


class GroupMembership(models.Model):
    group = models.ForeignKey(CampusGroup, on_delete=models.CASCADE)
    user = models.ForeignKey(CampusUser, on_delete=models.CASCADE)
    assigned_by = models.ForeignKey(CampusUser, null=True, blank=True, on_delete=models.SET_NULL, related_name="group_assignments")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["group", "user"], name="uniq_group_membership")]


class OfficialChannel(models.Model):
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name="official_channels")
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    audience_role = models.CharField(max_length=24, blank=True)
    audience_program = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["department", "name"], name="uniq_department_channel")]
    def __str__(self): return f"{self.department.name}: {self.name}"


class Community(models.Model):
    department = models.ForeignKey(Department, null=True, blank=True, on_delete=models.SET_NULL, related_name="communities")
    group = models.ForeignKey(CampusGroup, null=True, blank=True, on_delete=models.SET_NULL, related_name="communities")
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(CampusUser, on_delete=models.PROTECT, related_name="communities_created")
    is_public = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.name


class CommunityChannel(models.Model):
    community = models.ForeignKey(Community, on_delete=models.CASCADE, related_name="channels")
    name = models.CharField(max_length=100)
    channel_type = models.CharField(max_length=24, default="TEXT")
    sort_order = models.PositiveSmallIntegerField(default=0)
    class Meta:
        ordering = ["sort_order", "name"]
        constraints = [models.UniqueConstraint(fields=["community", "name"], name="uniq_community_channel")]


class Announcement(models.Model):
    class Audience(models.TextChoices):
        PUBLIC = "PUBLIC", "Public"
        ALL = "ALL_STAKEHOLDERS", "All stakeholders"
        ROLE = "ROLE", "Selected role"
        PROGRAM = "PROGRAM", "Selected program"
        GROUP = "GROUP", "Selected group"
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name="announcements")
    channel = models.ForeignKey(OfficialChannel, null=True, blank=True, on_delete=models.SET_NULL, related_name="announcements")
    author = models.ForeignKey(CampusUser, on_delete=models.PROTECT, related_name="announcements_authored")
    title = models.CharField(max_length=160)
    body = models.TextField()
    audience = models.CharField(max_length=24, choices=Audience.choices, default=Audience.ALL)
    audience_role = models.CharField(max_length=24, blank=True)
    audience_program = models.CharField(max_length=100, blank=True)
    audience_group = models.ForeignKey(CampusGroup, null=True, blank=True, on_delete=models.SET_NULL, related_name="announcements")
    published = models.BooleanField(default=True)
    pinned = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["-pinned", "-created_at"]


class AnnouncementComment(models.Model):
    announcement = models.ForeignKey(Announcement, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(CampusUser, on_delete=models.CASCADE)
    body = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)


class AnnouncementReaction(models.Model):
    announcement = models.ForeignKey(Announcement, on_delete=models.CASCADE, related_name="reactions")
    user = models.ForeignKey(CampusUser, on_delete=models.CASCADE)
    value = models.CharField(max_length=20, default="like")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["announcement", "user"], name="uniq_announcement_reaction")]


class CampusEvent(models.Model):
    class Audience(models.TextChoices):
        PUBLIC = "PUBLIC", "Public"
        ALL = "ALL_STAKEHOLDERS", "All stakeholders"
        ROLE = "ROLE", "Selected role"
        PROGRAM = "PROGRAM", "Selected program"
        GROUP = "GROUP", "Selected group"
    department = models.ForeignKey(Department, null=True, blank=True, on_delete=models.SET_NULL, related_name="events")
    created_by = models.ForeignKey(CampusUser, on_delete=models.PROTECT, related_name="events_created")
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=160, blank=True)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    required = models.BooleanField(default=False)
    audience = models.CharField(max_length=24, choices=Audience.choices, default=Audience.ALL)
    audience_role = models.CharField(max_length=24, blank=True)
    audience_program = models.CharField(max_length=100, blank=True)
    audience_group = models.ForeignKey(CampusGroup, null=True, blank=True, on_delete=models.SET_NULL, related_name="events")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["starts_at"]


class Conversation(models.Model):
    title = models.CharField(max_length=120, blank=True)
    is_public = models.BooleanField(default=False)
    official_channel = models.ForeignKey(OfficialChannel, null=True, blank=True, on_delete=models.CASCADE, related_name="conversations")
    community_channel = models.ForeignKey(CommunityChannel, null=True, blank=True, on_delete=models.CASCADE, related_name="conversations")
    members = models.ManyToManyField(CampusUser, through="ConversationMember", related_name="conversations")
    created_at = models.DateTimeField(default=timezone.now)


class ConversationMember(models.Model):
    class State(models.TextChoices):
        REQUESTED = "REQUESTED", "Message request"
        ACCEPTED = "ACCEPTED", "Accepted"
        MUTED = "MUTED", "Muted"
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="participants")
    user = models.ForeignKey(CampusUser, on_delete=models.CASCADE, related_name="conversation_memberships")
    state = models.CharField(max_length=16, choices=State.choices, default=State.ACCEPTED)
    joined_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["conversation", "user"], name="uniq_conversation_member")]


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(CampusUser, on_delete=models.CASCADE, related_name="messages_sent")
    body = models.CharField(max_length=4000)
    anonymous_to_peers = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    edited_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        ordering = ["created_at"]


class MessageReceipt(models.Model):
    class State(models.TextChoices):
        DELIVERED = "DELIVERED", "Delivered"
        READ = "READ", "Read"
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name="receipts")
    user = models.ForeignKey(CampusUser, on_delete=models.CASCADE)
    state = models.CharField(max_length=12, choices=State.choices, default=State.DELIVERED)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["message", "user"], name="uniq_message_receipt")]


class Friendship(models.Model):
    class State(models.TextChoices):
        PENDING = "PENDING", "Pending"
        ACCEPTED = "ACCEPTED", "Accepted"
        REJECTED = "REJECTED", "Rejected"
    requester = models.ForeignKey(CampusUser, on_delete=models.CASCADE, related_name="friend_requests_sent")
    recipient = models.ForeignKey(CampusUser, on_delete=models.CASCADE, related_name="friend_requests_received")
    state = models.CharField(max_length=12, choices=State.choices, default=State.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["requester", "recipient"], name="uniq_friend_request_direction")]


class UserControl(models.Model):
    class Kind(models.TextChoices):
        BLOCK = "BLOCK", "Block"
        MUTE = "MUTE", "Mute"
        RESTRICT = "RESTRICT", "Restrict"
    owner = models.ForeignKey(CampusUser, on_delete=models.CASCADE, related_name="controls_set")
    target = models.ForeignKey(CampusUser, on_delete=models.CASCADE, related_name="controls_received")
    kind = models.CharField(max_length=12, choices=Kind.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["owner", "target", "kind"], name="uniq_user_control")]


class Notification(models.Model):
    recipient = models.ForeignKey(CampusUser, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=140)
    body = models.TextField(blank=True)
    kind = models.CharField(max_length=32, default="INFO")
    link = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    class Meta:
        ordering = ["-created_at"]


class SupportTicket(models.Model):
    class Type(models.TextChoices):
        DEPARTMENT = "DEPARTMENT_REQUEST", "Department request"
        RECOVERY = "PASSWORD_RECOVERY", "Password recovery"
        GENERAL = "GENERAL", "General support"
    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Submitted"
        WAITING = "WAITING_REVIEW", "Waiting for review"
        IN_PROGRESS = "IN_PROGRESS", "In progress"
        RESPONDED = "RESPONDED", "Responded"
        RESOLVED = "RESOLVED", "Resolved"
        REJECTED = "REJECTED", "Rejected"
        CLOSED = "CLOSED", "Closed"
    owner = models.ForeignKey(CampusUser, on_delete=models.CASCADE, related_name="tickets")
    department = models.ForeignKey(Department, null=True, blank=True, on_delete=models.SET_NULL, related_name="tickets")
    reviewer = models.ForeignKey(CampusUser, null=True, blank=True, on_delete=models.SET_NULL, related_name="tickets_reviewed")
    ticket_type = models.CharField(max_length=24, choices=Type.choices, default=Type.DEPARTMENT)
    subject = models.CharField(max_length=160)
    body = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SUBMITTED)
    response = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class Report(models.Model):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        REVIEWING = "REVIEWING", "Reviewing"
        RESOLVED = "RESOLVED", "Resolved"
        DISMISSED = "DISMISSED", "Dismissed"
    reporter = models.ForeignKey(CampusUser, on_delete=models.CASCADE, related_name="reports_sent")
    target_type = models.CharField(max_length=40)
    target_id = models.CharField(max_length=80)
    reason = models.TextField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    reviewer = models.ForeignKey(CampusUser, null=True, blank=True, on_delete=models.SET_NULL, related_name="reports_reviewed")
    resolution = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)


class VisitorPass(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        RENEWED = "RENEWED", "Renewed"
        EXPIRED = "EXPIRED", "Expired"
        CLOSED = "CLOSED", "Closed"
    visitor = models.ForeignKey(CampusUser, on_delete=models.CASCADE, related_name="visitor_passes")
    issuer = models.ForeignKey(CampusUser, on_delete=models.PROTECT, related_name="passes_issued")
    pass_code = models.CharField(max_length=40, unique=True, default=make_pass_code)
    purpose = models.CharField(max_length=240)
    destination = models.CharField(max_length=160, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.ACTIVE)
    issued_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()


class VisitorLog(models.Model):
    visitor_pass = models.ForeignKey(VisitorPass, on_delete=models.CASCADE, related_name="logs")
    action = models.CharField(max_length=12, choices=[("TIME_IN", "Time in"), ("TIME_OUT", "Time out")])
    recorded_by = models.ForeignKey(CampusUser, on_delete=models.PROTECT)
    recorded_at = models.DateTimeField(auto_now_add=True)
    notes = models.CharField(max_length=240, blank=True)


class NavigationRequest(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Submitted"
        ROUTED = "ROUTED", "Routed"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"
    visitor = models.ForeignKey(CampusUser, on_delete=models.CASCADE, related_name="navigation_requests")
    visitor_pass = models.ForeignKey(VisitorPass, null=True, blank=True, on_delete=models.SET_NULL, related_name="navigation_requests")
    destination = models.CharField(max_length=180)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.SUBMITTED)
    handled_by = models.ForeignKey(CampusUser, null=True, blank=True, on_delete=models.SET_NULL, related_name="navigation_requests_handled")
    response = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Building(models.Model):
    name = models.CharField(max_length=120, unique=True)
    description = models.TextField(blank=True)
    x_percent = models.PositiveSmallIntegerField(default=50)
    y_percent = models.PositiveSmallIntegerField(default=50)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.name


class FloorPlan(models.Model):
    building = models.ForeignKey(Building, on_delete=models.CASCADE, related_name="floors")
    floor_label = models.CharField(max_length=60)
    preview_url = models.URLField(blank=True)
    notes = models.TextField(blank=True)
    class Meta:
        ordering = ["floor_label"]
        constraints = [models.UniqueConstraint(fields=["building", "floor_label"], name="uniq_building_floor")]


class CreditTransaction(models.Model):
    user = models.ForeignKey(CampusUser, on_delete=models.CASCADE, related_name="credit_transactions")
    actor = models.ForeignKey(CampusUser, null=True, blank=True, on_delete=models.SET_NULL, related_name="credit_actions")
    amount = models.IntegerField()
    reason = models.CharField(max_length=240)
    category = models.CharField(max_length=32, default="STAFF_ADJUSTMENT")
    created_at = models.DateTimeField(auto_now_add=True)


class AuditLog(models.Model):
    actor = models.ForeignKey(CampusUser, null=True, blank=True, on_delete=models.SET_NULL, related_name="audit_actions")
    target_user = models.ForeignKey(CampusUser, null=True, blank=True, on_delete=models.SET_NULL, related_name="audit_targets")
    action = models.CharField(max_length=80)
    entity_type = models.CharField(max_length=60)
    entity_id = models.CharField(max_length=80, blank=True)
    reason = models.TextField(blank=True)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-created_at"]


class ActivityEvent(models.Model):
    user = models.ForeignKey(CampusUser, on_delete=models.CASCADE, related_name="activity_events")
    summary = models.CharField(max_length=160)
    points = models.PositiveSmallIntegerField(default=0)
    is_public = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class CampusTask(models.Model):
    owner = models.ForeignKey(CampusUser, on_delete=models.CASCADE, related_name="campus_tasks")
    created_by = models.ForeignKey(CampusUser, on_delete=models.CASCADE, related_name="tasks_created")
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    due_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["completed_at", "due_at", "created_at"]


class EventAttendance(models.Model):
    class RSVP(models.TextChoices):
        GOING = "GOING", "Going"
        MAYBE = "MAYBE", "Maybe"
        NOT_GOING = "NOT_GOING", "Not going"

    event = models.ForeignKey(CampusEvent, on_delete=models.CASCADE, related_name="attendance")
    user = models.ForeignKey(CampusUser, on_delete=models.CASCADE, related_name="event_attendance")
    response = models.CharField(max_length=12, choices=RSVP.choices, default=RSVP.GOING)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["event", "user"], name="uniq_event_attendance")]


class TicketMessage(models.Model):
    ticket = models.ForeignKey(SupportTicket, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(CampusUser, on_delete=models.PROTECT, related_name="ticket_messages")
    body = models.TextField(max_length=4000)
    is_internal = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


class CreditPolicy(models.Model):
    action_key = models.CharField(max_length=40, unique=True)
    label = models.CharField(max_length=120)
    amount = models.SmallIntegerField(default=0)
    enabled = models.BooleanField(default=False)
    daily_limit = models.PositiveSmallIntegerField(default=1)
    updated_at = models.DateTimeField(auto_now=True)


class CreditAppeal(models.Model):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        APPROVED = "APPROVED", "Approved"
        DENIED = "DENIED", "Denied"

    transaction = models.ForeignKey(CreditTransaction, on_delete=models.PROTECT, related_name="appeals")
    user = models.ForeignKey(CampusUser, on_delete=models.CASCADE, related_name="credit_appeals")
    reason = models.TextField(max_length=2000)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.OPEN)
    reviewer = models.ForeignKey(CampusUser, null=True, blank=True, on_delete=models.SET_NULL, related_name="credit_appeals_reviewed")
    resolution = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["transaction"], name="uniq_credit_appeal_transaction")]
