from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from contact.models import Message
from contact.notifications import notify


class Command(BaseCommand):
    help = "Retry notifications for unread messages without a delivery timestamp."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=50)

    def handle(self, *args, **options):
        if not settings.CONTACT_NOTIFY_TO:
            self.stdout.write("Contact notifications are disabled.")
            return
        if options["limit"] <= 0:
            raise CommandError("The limit must be positive.")

        ids = (
            Message.objects.filter(is_read=False, notified_at__isnull=True)
            .order_by("created_at")
            .values_list("pk", flat=True)[: options["limit"]]
        )
        results = [notify(pk) for pk in ids]
        self.stdout.write(f"Sent {results.count(True)} notifications.")
        if False in results:
            raise CommandError("Some notifications are still pending.")
