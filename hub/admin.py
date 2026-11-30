from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import *

@admin.register(CampusUser)
class CampusUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Campus profile", {"fields": ("campus_id", "display_name", "role", "program", "credit_balance", "profile_public", "show_activity", "show_presence", "read_receipts", "theme", "cover_url", "avatar_url", "video_avatar_url", "video_avatar_approved", "dashboard_preferences")} ),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Campus profile", {"fields": ("campus_id", "display_name", "role", "program")} ),)
    list_display = ("username", "display_name", "campus_id", "role", "program", "is_active")
    list_filter = ("role", "program", "is_active")
    search_fields = ("username", "display_name", "campus_id")

for model in [Department, DepartmentStaff, CampusGroup, GroupMembership, OfficialChannel, Community, CommunityChannel, Announcement, AnnouncementComment, AnnouncementReaction, CampusEvent, Conversation, ConversationMember, Message, MessageReceipt, Friendship, UserControl, Notification, SupportTicket, Report, VisitorPass, VisitorLog, NavigationRequest, Building, FloorPlan, CreditTransaction]:
    admin.site.register(model)

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "actor", "action", "entity_type", "entity_id", "target_user")
    list_filter = ("action", "entity_type", "created_at")
    search_fields = ("action", "entity_type", "entity_id", "reason")
    readonly_fields = ("actor", "target_user", "action", "entity_type", "entity_id", "reason", "details", "created_at")
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
