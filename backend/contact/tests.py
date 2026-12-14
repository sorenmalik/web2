from datetime import datetime, timedelta, timezone
from io import StringIO
from unittest.mock import patch

from django.core import mail
from django.core.management import call_command
from django.test import TestCase, override_settings

from .models import Message, SubmissionWindow
from .views import MAX_SUBMISSIONS, WINDOW_SECONDS


@override_settings(
    CONTACT_NOTIFY_TO="",
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
)
class ContactTests(TestCase):
    url = "/api/contact/"
    form = {
        "name": "Visitor",
        "email": "visitor@example.com",
        "subject": "Portfolio question",
        "message": "Hello!\nCould you tell me more?",
        "website": "",
    }

    def submit(self, **fields):
        return self.client.post(
            self.url, {**self.form, **fields}, content_type="application/json"
        )

    def test_anonymous_write_only_inbox(self):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.submit(name=" Visitor ", is_read=True)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json(), {"detail": "Message received."})
        message = Message.objects.get()
        self.assertEqual(message.name, "Visitor")
        self.assertEqual(message.message, self.form["message"])
        self.assertFalse(message.is_read)
        self.assertIsNone(message.notified_at)
        self.assertFalse(mail.outbox)
        self.assertEqual(self.client.get(self.url).status_code, 405)
        self.assertEqual(self.client.post(self.url, self.form).status_code, 415)

    def test_invalid_input_and_bot_trap(self):
        response = self.submit(
            name="   ", email="invalid", subject="a\nb", message="x" * 5001
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()), {"name", "email", "subject", "message"})
        self.assertEqual(self.submit(website="https://example.org").status_code, 201)
        self.assertFalse(Message.objects.exists())

    @patch("contact.views.timezone.now")
    def test_window_is_per_client_and_expires(self, clock):
        clock.return_value = datetime(2026, 1, 1, tzinfo=timezone.utc)
        for _ in range(MAX_SUBMISSIONS):
            self.assertEqual(self.submit(message="").status_code, 400)
        self.client.defaults["HTTP_X_FORWARDED_FOR"] = "192.0.2.17"
        rejected = self.submit()
        self.assertEqual(rejected.status_code, 429)
        self.assertEqual(int(rejected["Retry-After"]), WINDOW_SECONDS)
        self.assertFalse(Message.objects.exists())
        first_digest = SubmissionWindow.objects.get().digest
        self.assertNotIn("127.0.0.1", first_digest)
        self.client.defaults["REMOTE_ADDR"] = "192.0.2.23"
        self.assertEqual(self.submit().status_code, 201)
        self.client.defaults["REMOTE_ADDR"] = "127.0.0.1"
        clock.return_value += timedelta(seconds=WINDOW_SECONDS)
        self.assertEqual(self.submit().status_code, 201)
        self.assertNotEqual(SubmissionWindow.objects.get().digest, first_digest)

    @override_settings(CONTACT_NOTIFY_TO="owner@example.org")
    def test_mail_failure_keeps_message_and_retry_is_idempotent(self):
        with (
            patch("contact.notifications.send_mail", side_effect=TimeoutError),
            self.assertLogs("contact.notifications", "WARNING"),
            self.captureOnCommitCallbacks(execute=True),
        ):
            self.assertEqual(self.submit().status_code, 201)

        message = Message.objects.get()
        self.assertIsNone(message.notified_at)
        for _ in range(2):
            call_command("retry_contact_notifications", stdout=StringIO())
        message.refresh_from_db()
        self.assertIsNotNone(message.notified_at)
        self.assertEqual(len(mail.outbox), 1)
        notification = mail.outbox[0]
        self.assertEqual(notification.to, ["owner@example.org"])
        self.assertNotIn(message.email, notification.body)
        self.assertNotIn(message.message, notification.body)
