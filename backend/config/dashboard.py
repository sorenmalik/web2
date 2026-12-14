from django.conf import settings
from django_otp.admin import OTPAdminAuthenticationForm, OTPAdminSite


class LoginForm(OTPAdminAuthenticationForm):
    def clean_otp(self, user):
        # A sole confirmed device needs no second form round trip.
        if user and not self.cleaned_data.get("otp_device"):
            devices = self.device_choices(user)
            if len(devices) == 1:
                self.cleaned_data["otp_device"] = devices[0][0]
        try:
            super().clean_otp(user)
        finally:
            # Never return the supplied password in the response HTML.
            self.fields["password"].widget.render_value = False


class PortfolioAdminSite(OTPAdminSite):
    login_template = "portfolio/login.html"
    login_form = LoginForm
    site_url = settings.FRONTEND_URL

    def __init__(self):
        super().__init__(name="admin")

    def index(self, request, extra_context=None):
        from portfolio.admin import dashboard_cards
        return super().index(request, {
            **(extra_context or {}), "dashboard_cards": dashboard_cards(self, request)
        })
