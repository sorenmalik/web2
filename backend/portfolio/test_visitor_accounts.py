from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse


class VisitorAccountTests(TestCase):
    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        self.password = "strong-example-password-842"
        self.form = {
            "username": "visitor",
            "email": "visitor@example.com",
            "password1": self.password,
            "password2": self.password,
        }

    def token(self, route):
        self.client.get(reverse(route))
        return self.client.cookies["csrftoken"].value

    def test_register_login_logout_without_staff_access(self):
        url = reverse("visitor-register")
        self.assertEqual(self.client.post(url, self.form).status_code, 403)
        csrf = self.token("visitor-register")
        response = self.client.post(url, {**self.form, "csrfmiddlewaretoken": csrf})
        self.assertRedirects(response, reverse("visitor-account"))
        user = get_user_model().objects.get(username="visitor")
        self.assertFalse(user.is_staff or user.is_superuser)
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 302)
        self.assertContains(self.client.get(reverse("visitor-account")), "visitor")
        self.assertEqual(self.client.get(reverse("visitor-logout")).status_code, 405)
        csrf = self.client.cookies["csrftoken"].value
        self.assertRedirects(self.client.post(reverse("visitor-logout"), {"csrfmiddlewaretoken": csrf}), reverse("visitor-login"))
        self.assertRedirects(self.client.get(reverse("visitor-account")), reverse("visitor-login"))
        csrf = self.token("visitor-login")
        response = self.client.post(reverse("visitor-login"), {
            "username": "visitor", "password": self.password, "csrfmiddlewaretoken": csrf,
        })
        self.assertRedirects(response, reverse("visitor-account"))

    def test_duplicate_email_rejected(self):
        get_user_model().objects.create_user("existing", "visitor@example.com", self.password)
        csrf = self.token("visitor-register")
        response = self.client.post(reverse("visitor-register"), {**self.form, "csrfmiddlewaretoken": csrf})
        self.assertContains(response, "already exists")
        self.assertFalse(get_user_model().objects.filter(username="visitor").exists())
