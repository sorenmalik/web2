import re
from hashlib import sha256

from django import forms
from django.contrib import admin, messages
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AdminUserCreationForm, UserCreationForm
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .models import OwnerSetupLink, Profile

User = get_user_model()
TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_-]{43}")


def portrait_context():
    profile = Profile.objects.filter(pk=1).only("name", "portrait").first()
    return {
        "portrait_name": profile.name if profile else "Soren Rezaee",
        "portrait_url": profile.portrait.url if profile and profile.portrait else "",
    }


class OwnerCreationForm(UserCreationForm):
    email = forms.EmailField(
        max_length=254, widget=forms.EmailInput(attrs={"autocomplete": "email"})
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")


class StaffCreationForm(AdminUserCreationForm):
    email = forms.EmailField(
        max_length=254, widget=forms.EmailInput(attrs={"autocomplete": "email"})
    )


def setup_digest(token):
    return sha256(token.encode("ascii")).hexdigest()


def valid_setup(link, digest):
    return (
        link is not None
        and link.used_at is None
        and link.expires_at > timezone.now()
        and constant_time_compare(link.digest, digest)
        and not User.objects.filter(is_superuser=True).exists()
    )


@never_cache
@require_http_methods(["GET", "POST"])
def owner_setup(request):
    form = OwnerCreationForm()
    active_token = ""
    error = ""
    if request.method == "POST":
        token = request.POST.get("setup_token", "")
        link = OwnerSetupLink.objects.first()
        if TOKEN_PATTERN.fullmatch(token) and valid_setup(link, setup_digest(token)):
            form = OwnerCreationForm(request.POST)
            active_token = token
            if form.is_valid():
                with transaction.atomic():
                    link = OwnerSetupLink.objects.select_for_update().first()
                    if valid_setup(link, setup_digest(token)):
                        user = form.save(commit=False)
                        user.is_staff = user.is_superuser = True
                        user.save()
                        link.used_at = timezone.now()
                        link.save(update_fields=["used_at"])
                        messages.success(request, "Your account is ready. Sign in to the dashboard.")
                        return redirect("admin:login")
                active_token = ""
        if not active_token:
            error = "This setup link is invalid, expired or already used."

    return render(request, "portfolio/setup.html", {
        **admin.site.each_context(request),
        **portrait_context(),
        "title": "Set up your account",
        "form": form,
        "setup_token": active_token,
        "setup_error": error,
    }, status=400 if error else 200)
