import secrets
from datetime import timedelta
from urllib.parse import urlsplit

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from portfolio.accounts import setup_digest
from portfolio.models import OwnerSetupLink


class Command(BaseCommand):
    help = "Create a private 48-hour link for the first owner to choose their credentials."

    def add_arguments(self, parser):
        parser.add_argument("--origin", default="http://localhost:8008")

    def handle(self, *args, **options):
        origin = urlsplit(options["origin"])
        loopback = origin.hostname in {"127.0.0.1", "localhost", "::1"}
        if (
            not origin.hostname
            or origin.username is not None
            or origin.password is not None
            or origin.path not in {"", "/"}
            or origin.query
            or origin.fragment
            or not (origin.scheme == "https" or (origin.scheme == "http" and loopback))
        ):
            raise CommandError("Supply an HTTPS origin or a loopback HTTP origin.")

        token = secrets.token_urlsafe(32)
        with transaction.atomic():
            OwnerSetupLink.objects.update_or_create(key=1, defaults={
                "digest": setup_digest(token),
                "expires_at": timezone.now() + timedelta(hours=48),
                "used_at": None,
            })
            if get_user_model().objects.filter(is_superuser=True).exists():
                raise CommandError("The owner account already exists.")

        self.stdout.write(f"{origin.scheme}://{origin.netloc}{reverse('owner-setup')}#{token}")
