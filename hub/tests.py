from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (
    Announcement,
    AuditLog,
    CampusEvent,
    CampusGroup,
    CampusUser,
    Community,
    CommunityChannel,
    Conversation,
    ConversationMember,
    CreditTransaction,
    Department,
    DepartmentStaff,
    Friendship,
    GroupMembership,
    Message,
    MessageReceipt,
    Notification,
    OfficialChannel,
    Report,
    SupportTicket,
    UserControl,
    VisitorLog,
    VisitorPass,
)


class CampusHubTestCase(TestCase):
    def setUp(self):
        self.student = CampusUser.objects.create_user(
            username="student01",
            password="campus-demo",
            display_name="Demo Student",
            program="Engineering",
            role=CampusUser.Role.STUDENT,
        )
        self.other_student = CampusUser.objects.create_user(
            username="student02",
            password="campus-demo",
            display_name="Other Demo Student",
            program="Business",
            role=CampusUser.Role.STUDENT,
        )
        self.admin = CampusUser.objects.create_user(
            username="admin",
            password="campus-demo",
            display_name="Demo Admin",
            role=CampusUser.Role.ADMIN,
        )
        self.staff = CampusUser.objects.create_user(
            username="deptstaff",
            password="campus-demo",
            display_name="Demo Department Staff",
            role=CampusUser.Role.DEPARTMENT_STAFF,
        )
        self.guard = CampusUser.objects.create_user(
            username="guard",
            password="campus-demo",
            display_name="Demo Guard",
            role=CampusUser.Role.GUARD,
        )
        self.department = Department.objects.create(
            name="Demo Engineering Office",
            slug="demo-engineering-office",
            public=True,
        )
        self.other_department = Department.objects.create(
            name="Demo Business Office",
            slug="demo-business-office",
            public=True,
        )
        DepartmentStaff.objects.create(department=self.department, user=self.staff)

    def test_public_home_uses_white_public_surface(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-surface="public"')

    def test_authenticated_user_theme_is_used_in_campus_area(self):
        self.student.theme = "pink"
        self.student.save(update_fields=["theme"])
        self.client.force_login(self.student)
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-surface="campus"')
        self.assertContains(response, 'data-theme="pink"')

    def test_user_cannot_act_on_announcement_outside_public_scope(self):
        private_department = Department.objects.create(
            name="Private Demo Office",
            slug="private-demo-office",
            public=False,
        )
        post = Announcement.objects.create(
            department=private_department,
            author=self.admin,
            title="Private staff notice",
            body="Not visible to students",
            audience=Announcement.Audience.PUBLIC,
        )
        self.client.force_login(self.student)
        response = self.client.post(reverse("post-action", args=[post.pk, "like"]))
        self.assertEqual(response.status_code, 404)
        self.assertEqual(post.reactions.count(), 0)

    def test_department_staff_cannot_create_event_for_unassigned_department(self):
        self.client.force_login(self.staff)
        response = self.client.post(reverse("event-create"), {
            "department": self.other_department.pk,
            "title": "Unauthorized event",
            "description": "Should not save",
            "location": "Demo",
            "starts_at": "2026-12-01T10:00",
            "ends_at": "2026-12-01T11:00",
            "audience": "PUBLIC",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(self.department.events.exists())

    def test_event_edit_is_authorized_and_audited(self):
        event = CampusEvent.objects.create(
            department=self.department,
            created_by=self.admin,
            title="Original synthetic event",
            location="Demo Hall",
            starts_at=timezone.now() + timedelta(days=2),
            ends_at=timezone.now() + timedelta(days=2, hours=1),
        )
        self.client.force_login(self.admin)
        response = self.client.post(reverse("event-edit", args=[event.pk]), {
            "department": str(self.department.pk),
            "title": "Updated synthetic event",
            "description": "Updated demo details only.",
            "location": "Demo Hall B",
            "starts_at": "2026-12-01T10:00",
            "ends_at": "2026-12-01T11:00",
            "required": "on",
            "audience": "ALL_STAKEHOLDERS",
            "audience_role": "",
            "audience_program": "",
            "audience_group": "",
        })
        self.assertEqual(response.status_code, 302)
        event.refresh_from_db()
        self.assertEqual(event.title, "Updated synthetic event")
        self.assertTrue(event.required)
        self.assertTrue(AuditLog.objects.filter(action="EVENT_UPDATED", entity_id=str(event.pk)).exists())

        other_event = CampusEvent.objects.create(
            department=self.other_department,
            created_by=self.admin,
            title="Other department event",
            starts_at=timezone.now() + timedelta(days=3),
            ends_at=timezone.now() + timedelta(days=3, hours=1),
        )
        self.client.force_login(self.staff)
        response = self.client.get(reverse("event-edit", args=[other_event.pk]))
        self.assertEqual(response.status_code, 403)

    def test_vice_admin_console_shows_aggregated_activity_counts(self):
        AuditLog.objects.create(actor=self.admin, action="SYNTHETIC_TEST", entity_type="test")
        Report.objects.create(
            reporter=self.student,
            target_type="announcement",
            target_id="synthetic-1",
            reason="Synthetic test report only",
        )
        vice_admin = CampusUser.objects.create_user(
            username="viceadmin",
            password="campus-demo",
            role=CampusUser.Role.VICE_ADMIN,
        )
        self.client.force_login(vice_admin)
        response = self.client.get(reverse("staff-console"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Operational activity")
        self.assertContains(response, "1 audit action")
        self.assertContains(response, "1 report")
        self.assertEqual(len(response.context["operations_trend"]), 7)

    def test_department_staff_cannot_borrow_another_assignees_publish_permission(self):
        DepartmentStaff.objects.filter(
            department=self.department, user=self.staff
        ).update(can_publish=False)
        other_manager = CampusUser.objects.create_user(
            username="anotherdeptstaff",
            password="campus-demo",
            role=CampusUser.Role.DEPARTMENT_STAFF,
        )
        DepartmentStaff.objects.create(
            department=self.department,
            user=other_manager,
            can_publish=True,
        )
        self.client.force_login(self.staff)
        response = self.client.post(reverse("event-create"), {
            "department": self.department.pk,
            "title": "Unauthorized same-department event",
            "description": "Another staff member has publishing access, not this user.",
            "location": "Demo",
            "starts_at": "2026-12-01T10:00",
            "ends_at": "2026-12-01T11:00",
            "audience": "PUBLIC",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(self.department.events.exists())

    def test_private_message_sender_must_wait_for_acceptance(self):
        self.client.force_login(self.student)
        response = self.client.post(reverse("start-message"), {"username": self.other_student.username})
        self.assertEqual(response.status_code, 302)
        conversation = Conversation.objects.get(is_public=False)
        self.assertTrue(self.other_student.notifications.filter(kind="MESSAGE_REQUEST").exists())
        response = self.client.post(reverse("conversation", args=[conversation.pk]), {"body": "Premature message"})
        self.assertEqual(response.status_code, 302)
        self.assertFalse(conversation.messages.exists())

        self.client.force_login(self.other_student)
        self.client.post(reverse("conversation", args=[conversation.pk]), {"accept": "1"})
        self.assertEqual(
            conversation.participants.get(user=self.other_student).state,
            ConversationMember.State.ACCEPTED,
        )
        self.client.force_login(self.student)
        self.client.post(reverse("conversation", args=[conversation.pk]), {"body": "Now accepted"})
        self.assertEqual(conversation.messages.count(), 1)
        self.assertTrue(self.other_student.notifications.filter(kind="MESSAGE").exists())

    def test_read_receipt_preference_controls_read_state(self):
        conversation = Conversation.objects.create(title="Receipt test")
        ConversationMember.objects.create(conversation=conversation, user=self.student)
        ConversationMember.objects.create(conversation=conversation, user=self.other_student)
        message = Message.objects.create(conversation=conversation, sender=self.student, body="Hello")
        receipt = MessageReceipt.objects.create(message=message, user=self.other_student)
        self.other_student.read_receipts = False
        self.other_student.save(update_fields=["read_receipts"])
        self.client.force_login(self.other_student)
        self.client.get(reverse("conversation", args=[conversation.pk]))
        receipt.refresh_from_db()
        self.assertEqual(receipt.state, MessageReceipt.State.DELIVERED)
        self.other_student.read_receipts = True
        self.other_student.save(update_fields=["read_receipts"])
        self.client.get(reverse("conversation", args=[conversation.pk]))
        receipt.refresh_from_db()
        self.assertEqual(receipt.state, MessageReceipt.State.READ)

    def test_guard_console_does_not_show_global_tickets(self):
        SupportTicket.objects.create(
            owner=self.student,
            ticket_type=SupportTicket.Type.GENERAL,
            subject="Private support subject",
            body="Synthetic support detail",
        )
        self.client.force_login(self.guard)
        response = self.client.get(reverse("staff-console"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Private support subject")

    def test_vice_admin_cannot_use_admin_account_management(self):
        vice_admin = CampusUser.objects.create_user(
            username="viceadmin",
            password="campus-demo",
            role=CampusUser.Role.VICE_ADMIN,
        )
        self.client.force_login(vice_admin)
        response = self.client.get(reverse("account-manage"))
        self.assertEqual(response.status_code, 403)

    def test_visitor_requires_time_in_before_time_out_and_no_duplicate_time_in(self):
        visitor = CampusUser.objects.create_user(
            username="visitor-demo",
            password="campus-demo",
            display_name="Demo Visitor",
            role=CampusUser.Role.VISITOR,
        )
        visitor_pass = VisitorPass.objects.create(
            visitor=visitor,
            issuer=self.guard,
            purpose="Demo visit",
            expires_at=timezone.now() + timedelta(hours=4),
        )
        self.client.force_login(self.guard)
        time_out = reverse("visitor-action", args=[visitor_pass.pk, "TIME_OUT"])
        self.client.post(time_out)
        self.assertEqual(visitor_pass.logs.count(), 0)

        time_in = reverse("visitor-action", args=[visitor_pass.pk, "TIME_IN"])
        self.client.post(time_in)
        self.client.post(time_in)
        self.assertEqual(visitor_pass.logs.count(), 1)
        self.client.post(time_out)
        self.assertEqual(visitor_pass.logs.count(), 2)
        self.assertEqual(list(visitor_pass.logs.order_by("recorded_at").values_list("action", flat=True)), ["TIME_IN", "TIME_OUT"])

    def test_signup_cannot_choose_privileged_role(self):
        response = self.client.post(reverse("signup"), {
            "username": "newdemo",
            "display_name": "New Demo",
            "program": "Engineering",
            "role": CampusUser.Role.ADMIN,
            "password1": "safe-demo-password-42",
            "password2": "safe-demo-password-42",
        })
        self.assertEqual(response.status_code, 302)
        created = CampusUser.objects.get(username="newdemo")
        self.assertEqual(created.role, CampusUser.Role.STUDENT)

    def test_public_chat_is_signed_in_and_renders(self):
        response = self.client.get(reverse("public-chat"))
        self.assertEqual(response.status_code, 302)
        self.client.force_login(self.student)
        response = self.client.get(reverse("public-chat"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-surface="campus"')

    def test_admin_credit_change_writes_ledger_and_audit(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("account-manage-detail", args=[self.student.pk]), {
            "display_name": self.student.display_name,
            "role": self.student.role,
            "program": self.student.program,
            "eligibility_status": self.student.eligibility_status,
            "is_active": "on",
            "credit_balance": "12",
            "credit_reason": "Synthetic test reward",
        })
        self.assertEqual(response.status_code, 302)
        self.student.refresh_from_db()
        self.assertEqual(self.student.credit_balance, 12)
        transaction = CreditTransaction.objects.get(user=self.student)
        self.assertEqual(transaction.amount, 12)
        self.assertEqual(transaction.reason, "Synthetic test reward")
        self.assertTrue(AuditLog.objects.filter(action="ACCOUNT_UPDATED", target_user=self.student).exists())

    def test_admin_can_edit_department_lifecycle_and_visibility(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("department-manage-detail", args=[self.department.pk]), {
            "name": self.department.name,
            "slug": self.department.slug,
            "category": "Academic office",
            "description": "Synthetic department details",
            "active": "on",
            "status": Department.Status.ON_HOLD,
            "email": "",
        })
        self.assertEqual(response.status_code, 302)
        self.department.refresh_from_db()
        self.assertEqual(self.department.status, Department.Status.ON_HOLD)
        self.assertFalse(self.department.public)
        self.assertTrue(AuditLog.objects.filter(
            action="DEPARTMENT_UPDATED", entity_id=str(self.department.pk)
        ).exists())

    def test_admin_can_assign_and_update_department_staff_permissions(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("department-staff-manage", args=[self.department.pk]), {
            "user": self.staff.pk,
            "can_manage_community": "on",
        })
        self.assertEqual(response.status_code, 302)
        assignment = DepartmentStaff.objects.get(department=self.department, user=self.staff)
        self.assertFalse(assignment.can_publish)
        self.assertTrue(assignment.can_manage_community)
        self.assertEqual(assignment.assigned_by, self.admin)

    def test_admin_can_create_group_and_save_eligible_members(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("group-manage"), {
            "name": "Synthetic Engineering Cohort",
            "group_type": "PROGRAM",
            "description": "Fictional program group",
        })
        self.assertEqual(response.status_code, 302)
        group = CampusGroup.objects.get(name="Synthetic Engineering Cohort")
        self.assertEqual(group.created_by, self.admin)

        response = self.client.post(reverse("group-manage-detail", args=[group.pk]), {
            "members": [self.student.pk, self.other_student.pk],
            "save_members": "1",
        })
        self.assertEqual(response.status_code, 302)
        memberships = GroupMembership.objects.filter(group=group)
        self.assertEqual(memberships.count(), 2)
        self.assertEqual(memberships.first().assigned_by, self.admin)
        self.assertTrue(AuditLog.objects.filter(
            action="GROUP_MEMBERS_UPDATED", entity_id=str(group.pk)
        ).exists())

    def test_non_admin_cannot_open_department_or_group_administration(self):
        self.client.force_login(self.student)
        for route in (
            reverse("department-manage"),
            reverse("department-manage-detail", args=[self.department.pk]),
            reverse("department-staff-manage", args=[self.department.pk]),
            reverse("group-manage"),
        ):
            with self.subTest(route=route):
                self.assertEqual(self.client.get(route).status_code, 403)

    def test_official_channel_role_audience_restricts_public_announcement(self):
        channel = OfficialChannel.objects.create(
            department=self.department,
            name="Staff-only notices",
            audience_role=CampusUser.Role.DEPARTMENT_STAFF,
        )
        Announcement.objects.create(
            department=self.department,
            channel=channel,
            author=self.admin,
            title="Restricted staff notice",
            body="Visible to department staff only.",
            audience=Announcement.Audience.PUBLIC,
        )
        url = reverse("department-detail", args=[self.department.slug])
        response = self.client.get(url)
        self.assertNotContains(response, "Restricted staff notice")

        self.client.force_login(self.student)
        response = self.client.get(url)
        self.assertNotContains(response, "Restricted staff notice")

        self.client.force_login(self.staff)
        response = self.client.get(url)
        self.assertContains(response, "Restricted staff notice")

    def test_official_channel_program_audience_restricts_public_announcement(self):
        channel = OfficialChannel.objects.create(
            department=self.department,
            name="Engineering notices",
            audience_program="Engineering",
        )
        Announcement.objects.create(
            department=self.department,
            channel=channel,
            author=self.admin,
            title="Engineering-only notice",
            body="Visible to Engineering program members.",
            audience=Announcement.Audience.PUBLIC,
        )
        url = reverse("department-detail", args=[self.department.slug])
        response = self.client.get(url)
        self.assertNotContains(response, "Engineering-only notice")

        self.client.force_login(self.student)
        response = self.client.get(url)
        self.assertContains(response, "Engineering-only notice")

        self.client.force_login(self.other_student)
        response = self.client.get(url)
        self.assertNotContains(response, "Engineering-only notice")

    def test_admin_console_links_to_department_and_group_administration(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("staff-console"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("department-manage"))
        self.assertContains(response, reverse("group-manage"))

    def test_vice_admin_can_manage_departments_but_not_accounts(self):
        vice_admin = CampusUser.objects.create_user(
            username="vice_department_admin",
            password="campus-demo",
            display_name="Vice Department Admin",
            role=CampusUser.Role.VICE_ADMIN,
        )
        self.client.force_login(vice_admin)
        response = self.client.get(reverse("staff-console"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("department-manage"))
        self.assertContains(response, "Manage campus structure")
        self.assertNotContains(response, reverse("account-manage"))
        self.assertEqual(self.client.get(reverse("department-manage")).status_code, 200)
        self.assertEqual(self.client.get(reverse("department-staff-manage", args=[self.department.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("account-manage")).status_code, 403)

    def test_operations_console_has_clear_empty_queue_states(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("staff-console"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Operational summary")
        self.assertContains(response, "Review queues")
        self.assertContains(response, "No open support queue")
        self.assertContains(response, "No reports in the queue")

    def test_admin_can_configure_official_channel_and_scoped_staff_can_add_section(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("official-channel-manage"), {
            "department": self.department.pk,
            "name": "Demo Notices",
            "description": "Synthetic official channel",
            "audience_role": "",
            "audience_program": "",
            "is_active": "on",
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(OfficialChannel.objects.filter(
            department=self.department, name="Demo Notices", is_active=True
        ).exists())

        response = self.client.post(reverse("community-manage"), {
            "department": self.department.pk,
            "group": "",
            "name": "Demo Engineering Community",
            "description": "Synthetic department community",
            "is_public": "on",
        })
        self.assertEqual(response.status_code, 302)
        community = Community.objects.get(name="Demo Engineering Community")

        self.client.force_login(self.staff)
        response = self.client.post(reverse("community-channels-manage", args=[community.pk]), {
            "name": "Questions",
            "channel_type": "Q_AND_A",
            "sort_order": "1",
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(CommunityChannel.objects.filter(
            community=community, name="Questions", channel_type="Q_AND_A"
        ).exists())

    def test_department_staff_cannot_manage_another_departments_community(self):
        other_community = Community.objects.create(
            department=self.other_department,
            name="Other office community",
            created_by=self.admin,
        )
        self.client.force_login(self.staff)
        response = self.client.get(reverse("community-manage-detail", args=[other_community.pk]))
        self.assertEqual(response.status_code, 403)
        response = self.client.get(reverse("community-channels-manage", args=[other_community.pk]))
        self.assertEqual(response.status_code, 403)

    def test_department_staff_without_community_permission_cannot_create_community(self):
        DepartmentStaff.objects.filter(
            department=self.department, user=self.staff
        ).update(can_manage_community=False)
        community_manager = CampusUser.objects.create_user(
            username="communitymanager",
            password="campus-demo",
            role=CampusUser.Role.DEPARTMENT_STAFF,
        )
        DepartmentStaff.objects.create(
            department=self.department,
            user=community_manager,
            can_publish=False,
            can_manage_community=True,
        )
        self.client.force_login(self.staff)
        response = self.client.post(reverse("community-manage"), {
            "department": self.department.pk,
            "group": "",
            "name": "Unauthorized community",
            "description": "Must not be created",
            "is_public": "on",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Community.objects.filter(name="Unauthorized community").exists())

    def test_announcement_cannot_use_another_departments_official_channel(self):
        foreign_channel = OfficialChannel.objects.create(
            department=self.other_department,
            name="Other office notices",
        )
        self.client.force_login(self.admin)
        response = self.client.post(reverse("department-detail", args=[self.department.slug]), {
            "department": self.other_department.pk,
            "channel": foreign_channel.pk,
            "title": "Misrouted announcement",
            "body": "This should not be published to another department's channel.",
            "audience": Announcement.Audience.PUBLIC,
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Announcement.objects.filter(title="Misrouted announcement").exists())

    def test_student_cannot_manage_official_channels_or_communities(self):
        community = Community.objects.create(
            department=self.department,
            name="Restricted demo community",
            created_by=self.admin,
        )
        self.client.force_login(self.student)
        for route in (
            reverse("official-channel-manage"),
            reverse("community-manage"),
            reverse("community-channels-manage", args=[community.pk]),
        ):
            with self.subTest(route=route):
                self.assertEqual(self.client.get(route).status_code, 403)


    def test_department_staff_ticket_queue_and_review_are_department_scoped(self):
        assigned = SupportTicket.objects.create(
            owner=self.student,
            department=self.department,
            ticket_type=SupportTicket.Type.DEPARTMENT,
            subject="Assigned synthetic request",
            body="Demo request detail",
        )
        foreign = SupportTicket.objects.create(
            owner=self.other_student,
            department=self.other_department,
            ticket_type=SupportTicket.Type.DEPARTMENT,
            subject="Foreign synthetic request",
            body="Must not be visible to this department staff member",
        )
        self.client.force_login(self.staff)
        response = self.client.get(reverse("staff-console"))
        self.assertContains(response, assigned.subject)
        self.assertNotContains(response, foreign.subject)
        response = self.client.post(reverse("review-ticket", args=[assigned.pk]), {
            "status": SupportTicket.Status.IN_PROGRESS,
            "response": "The assigned office is reviewing this request.",
        })
        self.assertEqual(response.status_code, 302)
        assigned.refresh_from_db()
        self.assertEqual(assigned.status, SupportTicket.Status.IN_PROGRESS)
        self.assertEqual(assigned.reviewer, self.staff)
        self.assertEqual(self.client.post(reverse("review-ticket", args=[foreign.pk]), {
            "status": SupportTicket.Status.IN_PROGRESS,
            "response": "Unauthorized",
        }).status_code, 403)

    def test_admin_can_edit_an_existing_floor_plan(self):
        from .models import Building, FloorPlan

        building = Building.objects.create(name="Synthetic Demo Building")
        floor = FloorPlan.objects.create(building=building, floor_label="Level 1", notes="Before edit")
        self.client.force_login(self.admin)
        edit_url = f"{reverse('building-manage-detail', args=[building.pk])}?floor={floor.pk}"
        response = self.client.post(edit_url, {
            "floor_label": "Level 1",
            "preview_url": "",
            "notes": "After edit",
            "save_floor": "1",
        })
        self.assertEqual(response.status_code, 302)
        floor.refresh_from_db()
        self.assertEqual(floor.notes, "After edit")
        self.assertTrue(AuditLog.objects.filter(action="FLOOR_PLAN_UPDATED", entity_id=str(building.pk)).exists())

    def test_admin_can_update_an_existing_credit_policy(self):
        from .models import CreditPolicy

        CreditPolicy.objects.create(
            action_key="TASK_CREATED",
            label="Old task policy",
            amount=1,
            enabled=True,
            daily_limit=1,
        )
        self.client.force_login(self.admin)
        response = self.client.post(reverse("credit-console"), {
            "action_key": "TASK_CREATED",
            "label": "Updated task policy",
            "amount": "-2",
            "enabled": "on",
            "daily_limit": "3",
            "save_policy": "1",
        })
        self.assertEqual(response.status_code, 302)
        policy = CreditPolicy.objects.get(action_key="TASK_CREATED")
        self.assertEqual(policy.label, "Updated task policy")
        self.assertEqual(policy.amount, -2)
        self.assertEqual(policy.daily_limit, 3)


    def test_audit_log_is_read_only_and_redacts_sensitive_fields_for_admin_and_vice_admin(self):
        AuditLog.objects.create(
            actor=self.admin,
            target_user=self.student,
            action="ACCOUNT_UPDATED",
            entity_type="user",
            entity_id=str(self.student.pk),
            reason="PRIVATE_REASON_SHOULD_NOT_RENDER",
            details={"note": "PRIVATE_DETAIL_SHOULD_NOT_RENDER"},
        )
        url = reverse("audit-log")

        self.client.force_login(self.admin)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Account Updated")
        self.assertContains(response, "Demo Admin")
        self.assertNotContains(response, "student01")
        self.assertNotContains(response, "PRIVATE_REASON_SHOULD_NOT_RENDER")
        self.assertNotContains(response, "PRIVATE_DETAIL_SHOULD_NOT_RENDER")
        self.assertEqual(self.client.post(url).status_code, 405)

        vice_admin = CampusUser.objects.create_user(
            username="viceadmin",
            password="campus-demo",
            display_name="Demo Vice Admin",
            role=CampusUser.Role.VICE_ADMIN,
        )
        self.client.force_login(vice_admin)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "PRIVATE_REASON_SHOULD_NOT_RENDER")
        self.assertNotContains(response, "PRIVATE_DETAIL_SHOULD_NOT_RENDER")

        self.client.force_login(self.student)
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_audit_log_can_filter_by_actor_without_exposing_sensitive_fields(self):
        AuditLog.objects.create(
            actor=self.admin,
            target_user=self.student,
            action="ACCOUNT_UPDATED",
            entity_type="user",
            entity_id=str(self.student.pk),
            reason="Synthetic private audit reason",
            details={"secret": "Synthetic private detail"},
        )
        self.client.force_login(self.admin)
        response = self.client.get(reverse("audit-log"), {"actor": self.admin.username})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Account Updated")
        self.assertContains(response, "Demo Admin")
        self.assertNotContains(response, "Synthetic private audit reason")
        self.assertNotContains(response, "Synthetic private detail")
        self.assertEqual(response.context["selected_actor"], self.admin.username)


    def test_announcement_share_link_enforces_program_audience(self):
        targeted = Announcement.objects.create(
            department=self.department,
            author=self.admin,
            title="Engineering-only linked notice",
            body="Synthetic targeted details.",
            audience=Announcement.Audience.PROGRAM,
            audience_program="Engineering",
        )
        url = reverse("announcement-detail", args=[targeted.pk])

        self.client.force_login(self.student)
        self.assertEqual(self.client.get(url).status_code, 200)

        self.client.force_login(self.other_student)
        self.assertEqual(self.client.get(url).status_code, 404)

        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 404)

        public_post = Announcement.objects.create(
            department=self.department,
            author=self.admin,
            title="Public linked notice",
            body="Synthetic public details.",
            audience=Announcement.Audience.PUBLIC,
        )
        self.assertEqual(self.client.get(reverse("announcement-detail", args=[public_post.pk])).status_code, 200)


    def test_feed_renders_share_controls_for_visible_announcement(self):
        post = Announcement.objects.create(
            department=self.department,
            author=self.admin,
            title="Shareable feed notice",
            body="Synthetic content for the feed link test.",
            audience=Announcement.Audience.PUBLIC,
        )
        share_url = reverse("announcement-detail", args=[post.pk])
        self.client.force_login(self.student)

        response = self.client.get(reverse("feed"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'data-copy-link="{share_url}"')
        self.assertContains(response, f'href="{share_url}"')


    def test_social_notifications_respect_mute_and_restrict_controls(self):
        post = Announcement.objects.create(
            department=self.department,
            author=self.other_student,
            title="Synthetic social notification notice",
            body="Synthetic content for moderation testing.",
            audience=Announcement.Audience.PUBLIC,
        )
        UserControl.objects.create(
            owner=self.other_student,
            target=self.student,
            kind=UserControl.Kind.MUTE,
        )
        self.client.force_login(self.student)

        self.client.post(reverse("post-action", args=[post.pk, "like"]))
        self.client.post(reverse("post-action", args=[post.pk, "comment"]), {"body": "Synthetic comment"})
        self.client.post(reverse("friend-request"), {"username": self.other_student.username})

        self.assertEqual(post.reactions.count(), 1)
        self.assertEqual(post.comments.count(), 1)
        self.assertTrue(Friendship.objects.filter(
            requester=self.student, recipient=self.other_student, state=Friendship.State.PENDING
        ).exists())
        self.assertFalse(self.other_student.notifications.exists())

        UserControl.objects.create(
            owner=self.other_student,
            target=self.student,
            kind=UserControl.Kind.RESTRICT,
        )
        self.assertEqual(self.client.post(reverse("post-action", args=[post.pk, "like"])).status_code, 404)
        self.assertEqual(self.client.post(reverse("post-action", args=[post.pk, "comment"]), {"body": "Blocked synthetic comment"}).status_code, 404)
        self.assertEqual(post.reactions.count(), 1)
        self.assertEqual(post.comments.count(), 1)

        self.client.post(reverse("friend-request"), {"username": self.staff.username})
        self.assertTrue(self.staff.notifications.filter(kind="FRIEND").exists())

        UserControl.objects.create(
            owner=self.admin,
            target=self.student,
            kind=UserControl.Kind.RESTRICT,
        )
        self.client.post(reverse("friend-request"), {"username": self.admin.username})
        self.assertFalse(Friendship.objects.filter(requester=self.student, recipient=self.admin).exists())
        self.assertFalse(self.admin.notifications.filter(kind="FRIEND").exists())
        self.client.post(reverse("start-message"), {"username": self.admin.username})
        self.assertFalse(
            Conversation.objects.filter(is_public=False, members=self.student)
            .filter(members=self.admin).exists()
        )


    def test_notification_mark_read_is_post_only_and_recipient_scoped(self):
        own_notification = Notification.objects.create(
            recipient=self.student,
            title="Synthetic private notification",
            kind="INFO",
        )
        other_notification = Notification.objects.create(
            recipient=self.other_student,
            title="Another user's synthetic notification",
            kind="INFO",
        )
        own_url = reverse("notification-mark-read", args=[own_notification.pk])
        other_url = reverse("notification-mark-read", args=[other_notification.pk])
        self.client.force_login(self.student)

        self.assertEqual(self.client.get(own_url).status_code, 405)
        self.assertEqual(self.client.post(other_url).status_code, 404)
        self.assertEqual(self.client.post(own_url).status_code, 302)

        own_notification.refresh_from_db()
        other_notification.refresh_from_db()
        self.assertTrue(own_notification.is_read)
        self.assertFalse(other_notification.is_read)


    def test_announcement_forwarding_checks_all_chat_recipients(self):
        conversation = Conversation.objects.create(title="Synthetic accepted chat")
        ConversationMember.objects.create(
            conversation=conversation,
            user=self.student,
            state=ConversationMember.State.ACCEPTED,
        )
        ConversationMember.objects.create(
            conversation=conversation,
            user=self.other_student,
            state=ConversationMember.State.ACCEPTED,
        )
        targeted = Announcement.objects.create(
            department=self.department,
            author=self.admin,
            title="Engineering-only forward test",
            body="Synthetic restricted details.",
            audience=Announcement.Audience.PROGRAM,
            audience_program="Engineering",
        )
        self.client.force_login(self.student)
        targeted_url = reverse("announcement-detail", args=[targeted.pk])

        response = self.client.get(targeted_url)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, f'value="{conversation.pk}"')
        response = self.client.post(targeted_url, {"conversation": str(conversation.pk)})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(conversation.messages.exists())

        public_post = Announcement.objects.create(
            department=self.department,
            author=self.admin,
            title="Public forward test",
            body="Synthetic public content.",
            audience=Announcement.Audience.PUBLIC,
        )
        public_url = reverse("announcement-detail", args=[public_post.pk])
        response = self.client.get(public_url)
        self.assertContains(response, f'value="{conversation.pk}"')
        response = self.client.post(public_url, {"conversation": str(conversation.pk)})
        self.assertEqual(response.status_code, 302)
        message = conversation.messages.get()
        self.assertEqual(message.sender, self.student)
        self.assertIn(public_url, message.body)
        self.assertTrue(MessageReceipt.objects.filter(message=message, user=self.other_student).exists())


    def test_public_anonymous_identity_reveal_requires_audit_reason_and_is_session_scoped(self):
        self.student.display_name = "ANON-IDENTITY-SENTINEL-9381"
        self.student.save(update_fields=["display_name"])
        conversation = Conversation.objects.create(title="Synthetic public chat", is_public=True)
        ConversationMember.objects.create(conversation=conversation, user=self.student)
        ConversationMember.objects.create(conversation=conversation, user=self.other_student)
        ConversationMember.objects.create(conversation=conversation, user=self.admin)
        message = Message.objects.create(
            conversation=conversation,
            sender=self.student,
            body="Synthetic anonymous safety-test message.",
            anonymous_to_peers=True,
        )
        reveal_url = reverse("public-message-reveal", args=[message.pk])

        self.client.force_login(self.admin)
        response = self.client.get(reverse("public-chat"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Anonymous member")
        self.assertNotContains(response, "ANON-IDENTITY-SENTINEL-9381")
        self.assertContains(response, f'action="{reveal_url}"')
        self.assertEqual(self.client.get(reveal_url).status_code, 405)

        self.client.post(reveal_url, {"reason": "short"})
        self.assertFalse(AuditLog.objects.filter(action="PUBLIC_MESSAGE_IDENTITY_REVEALED").exists())
        self.client.post(reveal_url, {"reason": "Safety review of a synthetic public message"})
        audit = AuditLog.objects.get(action="PUBLIC_MESSAGE_IDENTITY_REVEALED")
        self.assertEqual(audit.actor, self.admin)
        self.assertEqual(audit.target_user, self.student)
        self.assertEqual(audit.entity_type, "message")
        self.assertEqual(audit.entity_id, str(message.pk))
        self.assertEqual(audit.reason, "Safety review of a synthetic public message")

        response = self.client.get(reverse("public-chat"))
        self.assertContains(response, "ANON-IDENTITY-SENTINEL-9381 (revealed)")
        self.client.force_login(self.other_student)
        response = self.client.get(reverse("public-chat"))
        self.assertContains(response, "Anonymous member")
        self.assertNotContains(response, "ANON-IDENTITY-SENTINEL-9381")
        self.assertEqual(self.client.post(reveal_url, {"reason": "Unauthorized attempt"}).status_code, 403)

    def test_vice_admin_can_reveal_anonymous_public_message_with_audit(self):
        vice_admin = CampusUser.objects.create_user(
            username="vice_reveal_test",
            password="campus-demo",
            display_name="Vice Reveal Tester",
            role=CampusUser.Role.VICE_ADMIN,
        )
        conversation = Conversation.objects.create(title="Synthetic vice-admin public chat", is_public=True)
        ConversationMember.objects.create(conversation=conversation, user=self.student)
        ConversationMember.objects.create(conversation=conversation, user=vice_admin)
        message = Message.objects.create(
            conversation=conversation,
            sender=self.student,
            body="Synthetic vice-admin reveal test.",
            anonymous_to_peers=True,
        )
        self.client.force_login(vice_admin)
        self.assertEqual(self.client.get(reverse("public-chat")).status_code, 200)
        response = self.client.post(
            reverse("public-message-reveal", args=[message.pk]),
            {"reason": "Vice-admin review of a synthetic report"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(AuditLog.objects.filter(
            actor=vice_admin,
            target_user=self.student,
            action="PUBLIC_MESSAGE_IDENTITY_REVEALED",
            entity_id=str(message.pk),
        ).exists())


    def test_assigned_department_publisher_can_edit_and_audit_announcement(self):
        post = Announcement.objects.create(
            department=self.department,
            author=self.staff,
            title="Original synthetic notice",
            body="Original demo text.",
            audience=Announcement.Audience.PUBLIC,
        )
        edit_url = reverse("announcement-edit", args=[post.pk])
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(edit_url).status_code, 200)
        response = self.client.post(edit_url, {
            "department": str(self.department.pk),
            "title": "Updated synthetic notice",
            "body": "Updated demo text.",
            "audience": Announcement.Audience.PUBLIC,
            "published": "on",
        })
        self.assertEqual(response.status_code, 302)
        post.refresh_from_db()
        self.assertEqual(post.title, "Updated synthetic notice")
        self.assertEqual(post.body, "Updated demo text.")
        audit = AuditLog.objects.get(action="ANNOUNCEMENT_UPDATED", entity_id=str(post.pk))
        self.assertEqual(audit.actor, self.staff)
        self.assertIn("title", audit.details["changed_fields"])
        self.assertIn("body", audit.details["changed_fields"])

    def test_department_staff_cannot_edit_another_department_announcement(self):
        post = Announcement.objects.create(
            department=self.other_department,
            author=self.admin,
            title="Foreign synthetic notice",
            body="Not editable by this staff member.",
            audience=Announcement.Audience.PUBLIC,
        )
        self.client.force_login(self.staff)
        edit_url = reverse("announcement-edit", args=[post.pk])
        self.assertEqual(self.client.get(edit_url).status_code, 403)
        self.assertEqual(self.client.post(edit_url, {
            "department": str(self.department.pk),
            "title": "Unauthorized change",
            "body": "Must remain unchanged.",
            "audience": Announcement.Audience.PUBLIC,
        }).status_code, 403)
        post.refresh_from_db()
        self.assertEqual(post.title, "Foreign synthetic notice")
        self.assertFalse(AuditLog.objects.filter(action="ANNOUNCEMENT_UPDATED", entity_id=str(post.pk)).exists())


    def test_notification_categories_are_saved_respected_and_preserved_by_dashboard(self):
        self.student.dashboard_preferences = {"custom_key": "keep-me", "show_tasks": True}
        self.student.save(update_fields=["dashboard_preferences"])
        self.client.force_login(self.student)
        response = self.client.get(reverse("settings"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Social activity notifications")
        response = self.client.post(reverse("settings"), {
            "display_name": self.student.display_name,
            "program": self.student.program,
            "profile_public": "on",
            "show_activity": "on",
            "show_presence": "on",
            "read_receipts": "on",
            "notifications_enabled": "on",
            "quiet_hours_start": "",
            "quiet_hours_end": "",
            "theme": self.student.theme,
            "cover_url": "",
            "avatar_url": "",
            "notify_event_updates": "on",
        })
        self.assertEqual(response.status_code, 302)
        self.student.refresh_from_db()
        categories = self.student.dashboard_preferences["notification_categories"]
        self.assertFalse(categories["social"])
        self.assertTrue(categories["events"])
        self.assertFalse(categories["support"])

        response = self.client.post(reverse("dashboard"), {
            "show_quick_access": "on",
            "show_events": "on",
            "show_feed": "on",
            "show_tasks": "on",
            "show_tickets": "on",
        })
        self.assertEqual(response.status_code, 302)
        self.student.refresh_from_db()
        self.assertEqual(self.student.dashboard_preferences["custom_key"], "keep-me")
        self.assertEqual(self.student.dashboard_preferences["notification_categories"], categories)

        from .views import create_notification

        self.assertIsNone(create_notification(self.student, "Synthetic comment", kind="COMMENT"))
        self.assertIsNone(create_notification(self.student, "Synthetic ticket update", kind="TICKET"))
        self.assertIsNotNone(create_notification(self.student, "Synthetic RSVP update", kind="EVENT_RSVP"))
        self.assertIsNotNone(create_notification(self.student, "Synthetic event update", kind="EVENT"))
        self.assertIsNotNone(create_notification(self.student, "Eligibility updated", kind="ELIGIBILITY"))


    def test_official_channel_conversation_checks_audience_and_rechecks_access(self):
        channel = OfficialChannel.objects.create(
            department=self.department,
            name="Staff-only demo channel",
            audience_role=CampusUser.Role.DEPARTMENT_STAFF,
        )
        route = reverse("official-channel-conversation", args=[channel.pk])
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(route).status_code, 404)
        self.assertFalse(Conversation.objects.filter(official_channel=channel).exists())

        self.client.force_login(self.staff)
        response = self.client.get(reverse("messages"))
        self.assertContains(response, route)
        self.assertEqual(self.client.get(route).status_code, 302)
        room = Conversation.objects.get(official_channel=channel, community_channel__isnull=True)
        membership = ConversationMember.objects.get(conversation=room, user=self.staff)
        self.assertEqual(membership.state, ConversationMember.State.ACCEPTED)

        room_url = reverse("conversation", args=[room.pk])
        self.assertEqual(self.client.get(room_url).status_code, 200)
        self.assertEqual(self.client.post(room_url, {"body": "Synthetic official channel message"}).status_code, 302)
        self.assertTrue(Message.objects.filter(conversation=room, sender=self.staff).exists())

        channel.audience_role = CampusUser.Role.STUDENT
        channel.save(update_fields=["audience_role"])
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(room_url).status_code, 404)
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(route).status_code, 302)
        self.assertEqual(self.client.get(room_url).status_code, 200)


    def test_private_group_community_channel_requires_current_group_membership(self):
        group = CampusGroup.objects.create(name="Private demo channel group", created_by=self.admin)
        GroupMembership.objects.create(group=group, user=self.student, assigned_by=self.admin)
        community = Community.objects.create(
            group=group,
            name="Private demo community",
            created_by=self.admin,
            is_public=False,
        )
        channel = CommunityChannel.objects.create(
            community=community,
            name="questions",
            channel_type="Q_AND_A",
        )
        route = reverse("community-channel-conversation", args=[channel.pk])

        self.client.force_login(self.other_student)
        self.assertEqual(self.client.get(route).status_code, 404)
        self.client.force_login(self.student)
        response = self.client.get(reverse("messages"))
        self.assertContains(response, route)
        self.assertEqual(self.client.get(route).status_code, 302)
        room = Conversation.objects.get(community_channel=channel, official_channel__isnull=True)
        room_url = reverse("conversation", args=[room.pk])
        self.assertEqual(self.client.get(room_url).status_code, 200)
        self.assertEqual(self.client.post(room_url, {"body": "Synthetic community channel message"}).status_code, 302)
        self.assertTrue(Message.objects.filter(conversation=room, sender=self.student).exists())

        GroupMembership.objects.filter(group=group, user=self.student).delete()
        self.assertEqual(self.client.get(room_url).status_code, 404)


    def test_appearance_preferences_persist_and_render_on_shared_layout(self):
        self.student.dashboard_preferences = {
            "custom_key": "keep-me",
            "notification_categories": {"social": True, "events": False, "support": True},
        }
        self.student.save(update_fields=["dashboard_preferences"])
        self.client.force_login(self.student)
        response = self.client.post(reverse("settings"), {
            "display_name": self.student.display_name,
            "program": self.student.program,
            "profile_public": "on",
            "show_activity": "on",
            "show_presence": "on",
            "read_receipts": "on",
            "notifications_enabled": "on",
            "quiet_hours_start": "",
            "quiet_hours_end": "",
            "theme": "pink",
            "cover_url": "",
            "avatar_url": "",
            "background_style": "midnight",
            "interface_density": "compact",
            "notify_social_updates": "on",
            "notify_support_updates": "on",
        })
        self.assertEqual(response.status_code, 302)
        self.student.refresh_from_db()
        self.assertEqual(self.student.dashboard_preferences["background_style"], "midnight")
        self.assertEqual(self.student.dashboard_preferences["interface_density"], "compact")
        self.assertEqual(self.student.dashboard_preferences["custom_key"], "keep-me")
        self.assertEqual(self.student.dashboard_preferences["notification_categories"]["events"], False)

        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, 'data-background="midnight"')
        self.assertContains(response, 'data-density="compact"')
