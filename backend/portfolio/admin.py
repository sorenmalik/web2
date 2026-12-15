"""Portfolio editor and a permission-aware inbox overview."""

from django import forms
from django.conf import settings
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin
from django.urls import reverse

from contact.models import Message

from .accounts import StaffCreationForm
from .models import Entry, Page, Profile, SocialLink, Work

admin.site.site_header = "Soren · Portfolio"
admin.site.site_title = "Soren Portfolio"
admin.site.index_title = "Portfolio dashboard"


def dashboard_cards(site, request):
    """Use the same queryset and permissions as each linked changelist."""
    cards = []
    for model, label, filters in (
        (Message, "Unread messages", {"is_read__exact": False}),
        (Work, "Published projects", {"kind__exact": "project", "published__exact": True}),
        (Work, "Published edits", {"kind__exact": "edit", "published__exact": True}),
        (Page, "Pages", {}),
    ):
        editor = site.get_model_admin(model)
        if not editor.has_module_permission(request) or not editor.has_view_permission(request):
            continue
        opts = model._meta
        path = reverse(
            f"admin:{opts.app_label}_{opts.model_name}_changelist",
            current_app=site.name,
            query={k: int(v) if isinstance(v, bool) else v for k, v in filters.items()},
        )
        count = editor.get_queryset(request).filter(**filters).count()
        cards.append({"label": label, "url": path, "count": count})
    return cards


class UploadAdmin(admin.ModelAdmin):
    def formfield_for_dbfield(self, db_field, request, **kwargs):
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        if field and isinstance(field, forms.FileField) and settings.MEDIA_UPLOAD_LIMIT_MB:
            field.help_text = "Up to 3 MB per file and 4 MB total per save. Use a hosted video link for larger videos."
            field.widget.attrs["data-upload-limit"] = settings.MEDIA_UPLOAD_LIMIT_MB * 1024 * 1024
        return field

    class Media:
        js = ["portfolio/upload-limits.js"]


@admin.register(Profile)
class ProfileAdmin(UploadAdmin):
    list_display = ("name", "university")
    fieldsets = (
        ("Introduction", {"fields": ("name", "role_line_1", "role_line_2", "bio")}),
        ("Details", {"fields": ("university", "github")}),
        ("Portrait and résumé", {"fields": ("portrait", "cv")}),
    )

    def has_add_permission(self, request):
        return super().has_add_permission(request) and not Profile.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    list_display = ("title", "slug")
    search_fields = ("title", "description")

    def get_readonly_fields(self, request, obj=None):
        return ("slug",) if obj else ()

    def has_delete_permission(self, request, obj=None):
        # These slugs are also the public site's routes.
        return False


class OrderedContentAdmin(admin.ModelAdmin):
    list_editable = ("position", "published")
    list_per_page = 25


@admin.register(Entry)
class EntryAdmin(OrderedContentAdmin):
    list_display = ("title", "section", "position", "published")
    list_filter = ("section", "published")
    search_fields = ("title", "focus", "detail")
    ordering = ("section", "position", "pk")


@admin.register(Work)
class WorkAdmin(OrderedContentAdmin, UploadAdmin):
    list_display = ("title", "kind", "position", "published")
    list_filter = ("kind", "published")
    search_fields = ("title", "description", "technologies")
    fieldsets = (
        (None, {"fields": ("title", "kind", "description", "url", "technologies")}),
        ("Media", {"fields": ("image", "video")}),
        ("Visibility", {"fields": ("position", "published")}),
    )


@admin.register(SocialLink)
class SocialLinkAdmin(OrderedContentAdmin):
    list_display = ("title", "url", "position", "published")
    ordering = ("position", "pk")


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("subject", "name", "created_at", "is_read")
    ordering = ("-created_at",)
    list_filter = ("is_read", "created_at")
    search_fields = ("subject", "message", "name", "email")
    readonly_fields = ("name", "email", "subject", "message", "created_at", "notified_at")
    fields = (*readonly_fields, "is_read")
    actions = ["mark_read", "mark_unread"]

    def has_add_permission(self, request):
        return False

    @admin.action(description="Mark selected messages as read", permissions=["change"])
    def mark_read(self, request, queryset):
        self._set_read(request, queryset, True)

    @admin.action(description="Mark selected messages as unread", permissions=["change"])
    def mark_unread(self, request, queryset):
        self._set_read(request, queryset, False)

    def _set_read(self, request, queryset, value):
        count = queryset.exclude(is_read=value).update(is_read=value)
        self.message_user(request, f"Updated {count} messages.")


User = get_user_model()
admin.site.unregister(User)


@admin.register(User)
class PortfolioUserAdmin(UserAdmin):
    add_form = StaffCreationForm
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("username", "email", "usable_password", "password1", "password2"),
        }),
    )
