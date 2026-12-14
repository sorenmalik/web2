from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse
from django_otp.oath import TOTP
from django_otp.plugins.otp_totp.models import TOTPDevice

from contact.models import Message

from .models import Page, Profile, Work


class PortfolioTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_portfolio", verbosity=0)
        cls.password = "local-test-manager-5791"
        cls.staff = get_user_model().objects.create_superuser("test-editor", password=cls.password)
        cls.device = TOTPDevice.objects.create(user=cls.staff, name="Test authenticator")

    def otp(self):
        generator = TOTP(self.device.bin_key, self.device.step, self.device.t0, self.device.digits)
        return str(generator.token()).zfill(self.device.digits)

    def sign_in(self, client, otp):
        login = reverse("admin:login")
        client.get(login)
        return client.post(login, {
            "username": self.staff.username,
            "password": self.password,
            "otp_token": otp,
            "csrfmiddlewaretoken": client.cookies["csrftoken"].value,
        })

    def test_admin_requires_csrf_and_otp_then_can_edit_published_content(self):
        editor = Client(enforce_csrf_checks=True)
        login = reverse("admin:login")
        response = editor.get(login)
        self.assertContains(response, "Authenticator code")
        self.assertEqual(editor.post(login, {"username": self.staff.username}).status_code, 403)
        self.assertEqual(editor.get(reverse("admin:index")).status_code, 302)

        response = self.sign_in(editor, "")
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, self.password)
        self.assertEqual(editor.get(reverse("admin:index")).status_code, 302)

        response = self.sign_in(editor, self.otp())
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

    def test_staff_session_without_second_factor_cannot_read_messages(self):
        Message.objects.create(name="Visitor", email="visitor@example.com", subject="Private", message="Hello")
        self.client.force_login(self.staff)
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
            work.published = True
            work.save(update_fields=["published"])
            response = self.client.get(url, headers={"Range": "bytes=2-4"})
            self.assertEqual(response.status_code, 206)
            self.assertEqual(response.headers["Content-Range"], "bytes 2-4/10")
            self.assertEqual(b"".join(response.streaming_content), b"234")
            self.assertEqual(self.client.get(url, headers={"Range": "bytes=15-20"}).status_code, 416)
