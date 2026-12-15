"""Public visitor accounts, isolated from the staff dashboard."""
from django import forms
from django.contrib.auth import get_user_model, login
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.views import LoginView, LogoutView
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_http_methods

User = get_user_model()


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(max_length=254)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "password1", "password2")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email


@require_http_methods(["GET", "POST"])
def register(request):
    if request.user.is_authenticated:
        return redirect("visitor-account")
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                user = form.save(commit=False)
                user.is_staff = False
                user.is_superuser = False
                user.save()
        except IntegrityError:
            # A concurrent signup can win the unique username constraint.
            form.add_error("username", "Choose another username.")
        else:
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            return redirect("visitor-account")
    return render(request, "portfolio/visitor_auth.html", {"form": form, "mode": "register", "title": "Create an account"})


class VisitorLogin(LoginView):
    template_name = "portfolio/visitor_auth.html"
    authentication_form = AuthenticationForm
    redirect_authenticated_user = True
    next_page = reverse_lazy("visitor-account")

    def get_context_data(self, **kwargs):
        return {**super().get_context_data(**kwargs), "mode": "login", "title": "Sign in"}


class VisitorLogout(LogoutView):
    next_page = reverse_lazy("visitor-login")


@require_http_methods(["GET"])
def account(request):
    if not request.user.is_authenticated:
        return redirect("visitor-login")
    return render(request, "portfolio/visitor_auth.html", {"mode": "account", "title": "Your account"})
