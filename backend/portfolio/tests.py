from datetime import timedelta
from io import StringIO
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import urlsplit

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import CommandError
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from contact.models import Message

from .accounts import setup_digest
from .models import OwnerSetupLink, Page, Profile, Work


class PortfolioTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_portfolio", verbosity=0)
        cls.password = "local-test-manager-5791"
        cls.staff = get_user_model().objects.create_superuser("test-editor", password=cls.password)

    def test_password_login_requires_csrf_then_can_edit_published_content(self):
        editor = Client(enforce_csrf_checks=True)
        login = reverse("admin:login")
        response = editor.get(login)
        self.assertContains(response, 'name="username"')
        self.assertContains(response, 'name="password"')
        self.assertNotContains(response, "Authenticator")
        self.assertContains(response, 'alt="Soren Rezaee"')
        self.assertEqual(editor.post(login, {"username": self.staff.username}).status_code, 403)
        self.assertEqual(editor.get(reverse("admin:index")).status_code, 302)

        credentials = {
            "username": self.staff.username,
            "csrfmiddlewaretoken": editor.cookies["csrftoken"].value,
        }
        response = editor.post(login, {**credentials, "password": "incorrect-password"})
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "incorrect-password")
        self.assertEqual(editor.get(reverse("admin:index")).status_code, 302)

        response = editor.post(login, {**credentials, "password": self.password})
        self.assertEqual(response.status_code, 302)
        self.assertContains(editor.get(reverse("admin:index")), "Portfolio dashboard")
        update = reverse("admin:portfolio_page_change", args=["about"])
        new_description = "Published through the portfolio admin during a test."
        response = editor.post(update, {
            "title": "About Me",
            "description": new_description,
            "csrfmiddlewaretoken": editor.cookies["csrftoken"].value,
            "_save": "Save",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.get(reverse("content")).json()["pages"]["about"][1], new_description)

    def test_nonstaff_session_cannot_read_messages(self):
        Message.objects.create(name="Visitor", email="visitor@example.com", subject="Private", message="Hello")
        visitor = get_user_model().objects.create_user("visitor", password=self.password)
        self.client.force_login(visitor)
        inbox = reverse("admin:contact_message_changelist")
        self.assertEqual(self.client.get(inbox).status_code, 302)
        self.assertNotContains(self.client.get(reverse("content")), "visitor@example.com")

    def test_seed_is_idempotent_and_drafts_are_private(self):
        draft = Work.objects.filter(kind="project").first()
        draft.published = False
        draft.save(update_fields=["published"])
        Page.objects.filter(pk="about").update(title="My story")
        call_command("seed_portfolio", verbosity=0)
        data = self.client.get(reverse("content")).json()
        self.assertEqual(len(data["pages"]), 12)
        self.assertEqual(data["pages"]["about"][0], "My story")
        self.assertNotIn(draft.title, [item["title"] for item in data["projects"]])
        self.assertEqual(Profile.objects.count(), 1)

    def test_upload_access_and_video_byte_range(self):
        filename = "work/" + "a" * 32 + ".mp4"
        work = Work.objects.filter(kind="edit").first()
        with TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media):
            from django.core.files.storage import default_storage

            default_storage.save(filename, ContentFile(b"0123456789"))
            work.video.name = filename
            work.published = False
            work.save(update_fields=["video", "published"])
            url = reverse("uploaded-file", args=[filename])
            self.assertEqual(self.client.get(url).status_code, 404)
            staff_client = Client()
            staff_client.force_login(self.staff)
            preview = staff_client.get(url)
            self.assertEqual(preview.status_code, 200)
            self.assertEqual(b"".join(preview.streaming_content), b"0123456789")
            work.published = True
            work.save(update_fields=["published"])
            response = self.client.get(url, headers={"Range": "bytes=2-4"})
            self.assertEqual(response.status_code, 206)
            self.assertEqual(response.headers["Content-Range"], "bytes 2-4/10")
            self.assertEqual(b"".join(response.streaming_content), b"234")
            self.assertEqual(self.client.get(url, headers={"Range": "bytes=15-20"}).status_code, 416)


class OwnerSetupTests(TestCase):
    def setUp(self):
        call_command("seed_portfolio", stdout=StringIO())
        self.client = Client(enforce_csrf_checks=True)
        self.url = reverse("owner-setup")
        self.client.get(self.url)
        self.password = "archipelago-orbit-ruby-873"
        self.fields = {
            "username": "my-owner",
            "email": "owner@example.com",
            "password1": self.password,
            "password2": self.password,
            "csrfmiddlewaretoken": self.client.cookies["csrftoken"].value,
        }

    def create_link(self, **options):
        output = StringIO()
        call_command("create_owner_link", stdout=output, **options)
        return urlsplit(output.getvalue().strip()).fragment

    def test_owner_chooses_username_email_password_through_single_use_link(self):
        token = self.create_link()
        self.assertNotEqual(OwnerSetupLink.objects.get().digest, token)
        self.assertEqual(self.client.get(self.url).status_code, 200)
        response = self.client.post(self.url, {**self.fields, "setup_token": token})
        self.assertRedirects(response, reverse("admin:login"), fetch_redirect_response=False)
        user = get_user_model().objects.get(username=self.fields["username"])
        self.assertEqual(user.email, self.fields["email"])
        self.assertTrue(user.is_staff and user.is_superuser)
        self.assertTrue(user.check_password(self.password))
        self.assertIsNotNone(OwnerSetupLink.objects.get().used_at)

        self.assertEqual(self.client.post(self.url, {**self.fields, "setup_token": token}).status_code, 400)
        with self.assertRaises(CommandError):
            self.create_link()

        response = self.client.post(reverse("admin:login"), {
            "username": user.username,
            "password": self.password,
            "csrfmiddlewaretoken": self.fields["csrfmiddlewaretoken"],
        })
        self.assertEqual(response.status_code, 302)
        self.assertContains(self.client.get(reverse("admin:index")), "Portfolio dashboard")

    def test_csrf_and_email_are_required_and_invalid_form_does_not_use_link(self):
        token = self.create_link()
        self.assertEqual(Client(enforce_csrf_checks=True).post(self.url, {
            "setup_token": token,
        }).status_code, 403)
        response = self.client.post(self.url, {**self.fields, "email": "", "setup_token": token})
        self.assertTrue(response.context["form"].errors["email"])
        self.assertNotContains(response, self.password)
        self.assertFalse(get_user_model().objects.exists())
        self.assertTrue(OwnerSetupLink.objects.exists())

    def test_setup_rejects_absent_rotated_and_expired_tokens(self):
        self.assertEqual(self.client.post(self.url, self.fields).status_code, 400)
        previous = self.create_link()
        current = self.create_link()
        self.assertEqual(self.client.post(self.url, {**self.fields, "setup_token": previous}).status_code, 400)
        OwnerSetupLink.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.client.post(self.url, {**self.fields, "setup_token": current}).status_code, 400)
        self.assertFalse(get_user_model().objects.exists())


    def test_hosted_seed_preserves_the_expiration_on_restart(self):
        digest = setup_digest("a" * 43)
        with patch.dict("os.environ", {"OWNER_SETUP_DIGEST": digest}):
            call_command("seed_owner_link")
            link = OwnerSetupLink.objects.get()
            self.assertEqual(link.digest, digest)
            expired = timezone.now() - timedelta(minutes=1)
            OwnerSetupLink.objects.update(expires_at=expired)
            call_command("seed_owner_link")
        self.assertEqual(OwnerSetupLink.objects.get().expires_at, expired)

    def test_hosted_invite_cannot_be_used_again_after_account_creation(self):
        token = "a" * 43
        with patch.dict("os.environ", {"OWNER_SETUP_DIGEST": setup_digest(token)}):
            call_command("seed_owner_link")
            response = self.client.post(self.url, {**self.fields, "setup_token": token})
            self.assertRedirects(response, reverse("admin:login"), fetch_redirect_response=False)
            get_user_model().objects.filter(username=self.fields["username"]).delete()
            call_command("seed_owner_link")
        response = self.client.post(self.url, {**self.fields, "setup_token": token})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(get_user_model().objects.exists())
