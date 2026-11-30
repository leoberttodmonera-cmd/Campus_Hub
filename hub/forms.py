from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import (
    Announcement,
    Building,
    CampusEvent,
    CampusGroup,
    CampusTask,
    CampusUser,
    Community,
    CommunityChannel,
    CreditAppeal,
    CreditPolicy,
    Department,
    DepartmentStaff,
    EventAttendance,
    FloorPlan,
    GroupMembership,
    NavigationRequest,
    OfficialChannel,
    Report,
    SupportTicket,
)


class SignupForm(UserCreationForm):
    display_name = forms.CharField(max_length=120)
    campus_id = forms.CharField(
        max_length=20,
        required=False,
        help_text="Use a fictional demo ID beginning with DEMO- only; never enter a real student number.",
    )
    program = forms.CharField(max_length=100, initial="General")

    class Meta:
        model = CampusUser
        fields = ("username", "display_name", "campus_id", "program")

    def clean_campus_id(self):
        campus_id = self.cleaned_data.get("campus_id", "").strip().upper()
        if campus_id and not campus_id.startswith("DEMO-"):
            raise forms.ValidationError("Use a fictional ID beginning with DEMO-. Never enter a real campus ID.")
        return campus_id

    def save(self, commit=True):
        user = super().save(commit=False)
        user.display_name = self.cleaned_data["display_name"]
        user.program = self.cleaned_data["program"]
        user.role = CampusUser.Role.STUDENT
        user.eligibility_status = "PENDING"
        if self.cleaned_data.get("campus_id"):
            user.campus_id = self.cleaned_data["campus_id"]
        if commit:
            user.save()
        return user


class DepartmentForm(forms.ModelForm):
    slug = forms.SlugField(required=False, help_text="Optional; generated from the name if left blank.")

    class Meta:
        model = Department
        fields = ("name", "slug", "category", "description", "public", "active", "status", "email")
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}

    def clean_slug(self):
        slug = self.cleaned_data.get("slug", "")
        if slug and Department.objects.filter(slug=slug).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("That department URL is already in use.")
        return slug


class DepartmentStaffAssignmentForm(forms.ModelForm):
    class Meta:
        model = DepartmentStaff
        fields = ("user", "can_publish", "can_manage_community")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["user"].queryset = CampusUser.objects.filter(
            role=CampusUser.Role.DEPARTMENT_STAFF,
            is_active=True,
        ).order_by("display_name", "username")


class CampusGroupForm(forms.ModelForm):
    group_type = forms.ChoiceField(choices=(
        ("PROGRAM", "Program"),
        ("STAKEHOLDER", "Stakeholder group"),
        ("CLUB", "Club or organization"),
        ("OTHER", "Other"),
    ))

    class Meta:
        model = CampusGroup
        fields = ("name", "group_type", "description")
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}


class GroupMembershipForm(forms.Form):
    members = forms.ModelMultipleChoiceField(
        queryset=CampusUser.objects.none(),
        required=False,
        widget=forms.SelectMultiple(attrs={"size": 10}),
        help_text="Choose active fictional demo accounts only.",
    )

    def __init__(self, *args, group=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["members"].queryset = CampusUser.objects.filter(
            is_active=True,
            role__in=(CampusUser.Role.STUDENT, CampusUser.Role.STAKEHOLDER),
        ).order_by("display_name", "username")
        if group is not None and not self.is_bound:
            self.initial["members"] = group.members.filter(is_active=True)


class OfficialChannelForm(forms.ModelForm):
    class Meta:
        model = OfficialChannel
        fields = (
            "department", "name", "description", "audience_role",
            "audience_program", "is_active",
        )
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}


class CommunityForm(forms.ModelForm):
    class Meta:
        model = Community
        fields = ("department", "group", "name", "description", "is_public")
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user and user.role == CampusUser.Role.DEPARTMENT_STAFF:
            self.fields["department"].queryset = Department.objects.filter(
                staff_assignments__user=user,
                staff_assignments__can_manage_community=True,
                active=True,
                status=Department.Status.ACTIVE,
            ).distinct()
            self.fields["group"].queryset = CampusGroup.objects.none()

    def clean(self):
        data = super().clean()
        department, group = data.get("department"), data.get("group")
        if bool(department) == bool(group):
            raise forms.ValidationError("Choose exactly one owner: a department or a group.")
        return data


class CommunityChannelForm(forms.ModelForm):
    channel_type = forms.ChoiceField(choices=(
        ("TEXT", "Discussion"),
        ("ANNOUNCEMENTS", "Announcements"),
        ("RESOURCES", "Resources"),
        ("Q_AND_A", "Questions and answers"),
    ))

    class Meta:
        model = CommunityChannel
        fields = ("name", "channel_type", "sort_order")

    def __init__(self, *args, community=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.community = community or getattr(self.instance, "community", None)

    def clean_name(self):
        name = self.cleaned_data.get("name", "")
        if self.community and CommunityChannel.objects.filter(
            community=self.community, name=name
        ).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("That section name is already used in this community.")
        return name


class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = (
            "department", "channel", "title", "body", "audience", "audience_role",
            "audience_program", "audience_group", "published", "pinned",
        )
        widgets = {"body": forms.Textarea(attrs={"rows": 6})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        departments = Department.objects.filter(active=True, status=Department.Status.ACTIVE)
        if user and user.role == CampusUser.Role.DEPARTMENT_STAFF:
            departments = Department.objects.filter(
                staff_assignments__user=user,
                staff_assignments__can_publish=True,
                active=True,
                status=Department.Status.ACTIVE,
            ).distinct()
        self.fields["department"].queryset = departments.distinct()
        channels = OfficialChannel.objects.filter(
            is_active=True,
            department__in=departments,
        )
        if self.is_bound:
            selected_department_id = self.data.get(self.add_prefix("department"))
            if selected_department_id:
                channels = channels.filter(department_id=selected_department_id)
        else:
            selected_department = self.initial.get("department") or self.instance.department_id
            if selected_department:
                channels = channels.filter(
                    department_id=getattr(selected_department, "pk", selected_department)
                )
        self.fields["channel"].queryset = channels


class EventForm(forms.ModelForm):
    starts_at = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        input_formats=["%Y-%m-%dT%H:%M"],
    )
    ends_at = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        input_formats=["%Y-%m-%dT%H:%M"],
    )

    class Meta:
        model = CampusEvent
        fields = (
            "department", "title", "description", "location", "starts_at", "ends_at",
            "required", "audience", "audience_role", "audience_program", "audience_group",
        )
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        departments = Department.objects.filter(active=True, status=Department.Status.ACTIVE)
        if user and user.role == CampusUser.Role.DEPARTMENT_STAFF:
            departments = Department.objects.filter(
                staff_assignments__user=user,
                staff_assignments__can_publish=True,
                active=True,
                status=Department.Status.ACTIVE,
            ).distinct()
        self.fields["department"].queryset = departments.distinct()

    def clean(self):
        data = super().clean()
        starts_at, ends_at = data.get("starts_at"), data.get("ends_at")
        if starts_at and ends_at and ends_at < starts_at:
            self.add_error("ends_at", "The end time must be after the start time.")
        return data


class TicketForm(forms.ModelForm):
    class Meta:
        model = SupportTicket
        fields = ("ticket_type", "department", "subject", "body")
        widgets = {"body": forms.Textarea(attrs={"rows": 5})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["department"].queryset = Department.objects.filter(
            active=True, status=Department.Status.ACTIVE, public=True
        )


class RecoveryForm(forms.Form):
    username = forms.CharField(max_length=150)
    details = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 4}),
        help_text="Do not include passwords or sensitive personal data.",
    )


class TicketReviewForm(forms.ModelForm):
    class Meta:
        model = SupportTicket
        fields = ("status", "response")
        widgets = {"response": forms.Textarea(attrs={"rows": 4})}


class ReportForm(forms.ModelForm):
    class Meta:
        model = Report
        fields = ("target_type", "target_id", "reason")
        widgets = {"reason": forms.Textarea(attrs={"rows": 4})}


class ReportReviewForm(forms.ModelForm):
    class Meta:
        model = Report
        fields = ("status", "resolution")
        widgets = {"resolution": forms.Textarea(attrs={"rows": 3})}


class ProfileSettingsForm(forms.ModelForm):
    background_style = forms.ChoiceField(
        required=False,
        choices=(
            ("aurora", "Aurora glass"),
            ("midnight", "Midnight glass"),
            ("pearl", "Pearl glass"),
            ("plain", "Plain background"),
        ),
        label="Campus background",
        help_text="Choose the background atmosphere used behind your signed-in campus pages.",
    )
    interface_density = forms.ChoiceField(
        required=False,
        choices=(("comfortable", "Comfortable"), ("compact", "Compact")),
        label="Interface density",
        help_text="Compact reduces spacing; comfortable keeps a more relaxed reading rhythm.",
    )
    notify_social_updates = forms.BooleanField(
        required=False,
        label="Social activity notifications",
        help_text="Reactions, comments, friend requests, and private-message notifications.",
    )
    notify_event_updates = forms.BooleanField(
        required=False,
        label="Event RSVP notifications",
    )
    notify_support_updates = forms.BooleanField(
        required=False,
        label="Support ticket update notifications",
    )

    class Meta:
        model = CampusUser
        fields = (
            "display_name", "program", "profile_public", "show_activity", "show_presence",
            "read_receipts", "notifications_enabled", "quiet_hours_start", "quiet_hours_end",
            "theme", "cover_url", "avatar_url",
        )
        widgets = {
            "quiet_hours_start": forms.TimeInput(attrs={"type": "time"}),
            "quiet_hours_end": forms.TimeInput(attrs={"type": "time"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        preferences = getattr(self.instance, "dashboard_preferences", {})
        categories = preferences.get("notification_categories", {}) if isinstance(preferences, dict) else {}
        if not isinstance(categories, dict):
            categories = {}
        self.fields["background_style"].initial = preferences.get("background_style", "aurora")
        self.fields["interface_density"].initial = preferences.get("interface_density", "comfortable")
        self.fields["notify_social_updates"].initial = categories.get("social", True) is not False
        self.fields["notify_event_updates"].initial = categories.get("events", True) is not False
        self.fields["notify_support_updates"].initial = categories.get("support", True) is not False

    def clean(self):
        data = super().clean()
        start, end = data.get("quiet_hours_start"), data.get("quiet_hours_end")
        if bool(start) != bool(end):
            raise forms.ValidationError("Set both quiet-hour times, or clear both.")
        if start and end and start == end:
            raise forms.ValidationError("Quiet-hour start and end must be different.")
        return data


class StaffAccountForm(forms.ModelForm):
    credit_reason = forms.CharField(
        required=False,
        max_length=240,
        label="Reason for credit change",
        help_text="Required only when changing the credit balance.",
    )

    class Meta:
        model = CampusUser
        fields = (
            "display_name", "role", "program", "is_active", "eligibility_status",
            "video_avatar_approved", "credit_balance",
        )

    def clean(self):
        data = super().clean()
        new_balance = data.get("credit_balance")
        if self.instance.pk and new_balance is not None and new_balance != self.instance.credit_balance:
            if not data.get("credit_reason", "").strip():
                self.add_error("credit_reason", "Enter a reason to record this credit adjustment.")
        return data


class BuildingForm(forms.ModelForm):
    x_percent = forms.IntegerField(min_value=0, max_value=100, initial=50)
    y_percent = forms.IntegerField(min_value=0, max_value=100, initial=50)

    class Meta:
        model = Building
        fields = ("name", "description", "x_percent", "y_percent", "active")


class FloorPlanForm(forms.ModelForm):
    class Meta:
        model = FloorPlan
        fields = ("floor_label", "preview_url", "notes")


class VisitorPassForm(forms.Form):
    visitor_name = forms.CharField(max_length=120)
    purpose = forms.CharField(max_length=240)
    destination = forms.CharField(max_length=160, required=False)
    expires_hours = forms.IntegerField(min_value=1, max_value=72, initial=8)


class NavigationRequestForm(forms.ModelForm):
    class Meta:
        model = NavigationRequest
        fields = ("destination", "message")
        widgets = {"message": forms.Textarea(attrs={"rows": 3})}


class CampusTaskForm(forms.ModelForm):
    due_at = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        input_formats=["%Y-%m-%dT%H:%M"],
    )

    class Meta:
        model = CampusTask
        fields = ("title", "description", "due_at")
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}


class EventAttendanceForm(forms.ModelForm):
    class Meta:
        model = EventAttendance
        fields = ("response",)


class CreditPolicyForm(forms.ModelForm):
    action_key = forms.ChoiceField(choices=(
        ("ANNOUNCEMENT_PUBLISHED", "Announcement published"),
        ("EVENT_CREATED", "Campus event created"),
        ("TASK_CREATED", "Personal task created"),
    ))

    class Meta:
        model = CreditPolicy
        fields = ("action_key", "label", "amount", "enabled", "daily_limit")


class CreditAppealForm(forms.ModelForm):
    class Meta:
        model = CreditAppeal
        fields = ("transaction", "reason")
        widgets = {"reason": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user:
            self.fields["transaction"].queryset = user.credit_transactions.order_by("-created_at")


class TicketReplyForm(forms.Form):
    body = forms.CharField(max_length=4000, widget=forms.Textarea(attrs={"rows": 4}))


class EligibilityReviewForm(forms.ModelForm):
    class Meta:
        model = CampusUser
        fields = ("eligibility_status",)


class DashboardPanelsForm(forms.Form):
    show_quick_access = forms.BooleanField(required=False, initial=True)
    show_events = forms.BooleanField(required=False, initial=True)
    show_feed = forms.BooleanField(required=False, initial=True)
    show_tasks = forms.BooleanField(required=False, initial=True)
    show_tickets = forms.BooleanField(required=False, initial=True)


class VideoAvatarRequestForm(forms.Form):
    video_avatar_url = forms.URLField(
        help_text="Use a non-sensitive demo clip URL only. Uploads and real personal media are disabled in this local demo."
    )

    def clean_video_avatar_url(self):
        url = self.cleaned_data["video_avatar_url"]
        if not url.lower().startswith("https://"):
            raise forms.ValidationError("Use an HTTPS link.")
        return url
