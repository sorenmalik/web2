import os
import re
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from portfolio.models import OwnerSetupLink


class Command(BaseCommand):
    help = "Prepare the first owner's private signup link on hosts without a shell."

    @transaction.atomic
    def handle(self, *args, **options):
        digest = os.getenv("OWNER_SETUP_DIGEST", "")
        if not digest:
            return
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise CommandError("OWNER_SETUP_DIGEST must be the SHA-256 digest of the private link.")

        link, _ = OwnerSetupLink.objects.select_for_update().get_or_create(
            key=1, defaults={"digest": digest, "expires_at": timezone.now() + timedelta(hours=48)}
        )
        active_owner = get_user_model().objects.filter(is_superuser=True).exists()
        if active_owner and link.used_at is None:
            link.used_at = timezone.now()
            link.save(update_fields=["used_at"])
        elif not active_owner and link.digest != digest:
            link.digest = digest
            link.expires_at = timezone.now() + timedelta(hours=48)
            link.used_at = None
            link.save(update_fields=["digest", "expires_at", "used_at"])
