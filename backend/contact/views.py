from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from django.utils.crypto import salted_hmac
from rest_framework import serializers, status
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    parser_classes,
    permission_classes,
    renderer_classes,
)
from rest_framework.parsers import JSONParser
from rest_framework.permissions import AllowAny
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response

from .models import Message, SubmissionWindow
from .notifications import notify

WINDOW_SECONDS = 600
MAX_SUBMISSIONS = 5


class ContactForm(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ("name", "email", "subject", "message")


def retry_after(address):
    """Reserve one attempt atomically. Return zero if it was accepted."""
    now = timezone.now()
    wait = WINDOW_SECONDS - int(now.timestamp()) % WINDOW_SECONDS
    expires_at = now.replace(microsecond=0) + timedelta(seconds=wait)
    # Rotate the hash each window. Never persist the IP or trust forwarded headers.
    digest = salted_hmac(
        "contact.submissions", f"{expires_at.timestamp()}:{address}", algorithm="sha256"
    ).hexdigest()
    counters = SubmissionWindow.objects
    counters.filter(expires_at__lte=now).delete()
    counters.get_or_create(digest=digest, defaults={"expires_at": expires_at})
    accepted = counters.filter(digest=digest, count__lt=MAX_SUBMISSIONS).update(
        count=F("count") + 1
    )
    return 0 if accepted else wait


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@parser_classes([JSONParser])
@renderer_classes([JSONRenderer])
def contact(request):
    wait = retry_after(request.META.get("REMOTE_ADDR", "unknown"))
    if wait:
        return Response(
            {"detail": "Too many messages. Please try again later."},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
            headers={"Retry-After": str(wait)},
        )

    received = Response({"detail": "Message received."}, status=status.HTTP_201_CREATED)
    if isinstance(request.data, dict) and request.data.get("website"):
        return received

    form = ContactForm(data=request.data)
    form.is_valid(raise_exception=True)
    message = form.save()
    if settings.CONTACT_NOTIFY_TO:
        transaction.on_commit(lambda: notify(message.pk), robust=True)
    return received
