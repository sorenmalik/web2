import logging

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from .models import Message

logger = logging.getLogger(__name__)


@transaction.atomic
def notify(message_id):
    """Return True if sent, False on delivery failure, None if no alert is due."""
    if not settings.CONTACT_NOTIFY_TO:
        return None
    # Keep simultaneous retries from delivering the same notification twice.
    message = (
        Message.objects.select_for_update()
        .filter(pk=message_id, is_read=False, notified_at__isnull=True)
        .first()
    )
    if not message:
        return None

    try:
        sent = send_mail(
            subject="New portfolio message",
            message="Open the portfolio administration inbox to read your new message.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[settings.CONTACT_NOTIFY_TO],
        )
    except (OSError, ValueError):
        sent = 0
    if not sent:
        logger.warning("Contact notification %s pending retry", message_id)
        return False
    message.notified_at = timezone.now()
    message.save(update_fields=["notified_at"])
    return True
