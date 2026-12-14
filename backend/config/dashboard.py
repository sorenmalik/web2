from django.conf import settings
from django.contrib.admin import AdminSite


class PortfolioAdminSite(AdminSite):
    login_template = "portfolio/login.html"
    site_url = settings.FRONTEND_URL

    def login(self, request, extra_context=None):
        from portfolio.accounts import portrait_context

        return super().login(request, {**portrait_context(), **(extra_context or {})})

    def index(self, request, extra_context=None):
        from portfolio.admin import dashboard_cards

        return super().index(request, {
            **(extra_context or {}), "dashboard_cards": dashboard_cards(self, request)
        })
