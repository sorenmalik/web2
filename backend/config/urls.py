from django.contrib import admin
from django.db import connection
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.http import require_safe

from contact.views import contact
from portfolio.accounts import owner_setup
from portfolio.content import content
from portfolio.media import uploaded_file
from portfolio.visitor_accounts import VisitorLogin, VisitorLogout, account, register


@require_safe
def health(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("account/login/", VisitorLogin.as_view(), name="visitor-login"),
    path("account/register/", register, name="visitor-register"),
    path("account/logout/", VisitorLogout.as_view(), name="visitor-logout"),
    path("account/", account, name="visitor-account"),
    path("admin/setup/", owner_setup, name="owner-setup"),
    path("admin/", admin.site.urls),
    path("api/health/", health, name="health"),
    path("api/content/", content, name="content"),
    path("api/contact/", contact, name="contact"),
    path("uploads/<path:name>", uploaded_file, name="uploaded-file"),
]
