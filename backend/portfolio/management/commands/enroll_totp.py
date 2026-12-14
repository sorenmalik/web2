"""Enroll the owner's authenticator through a trusted server terminal."""
import getpass
import sys

import qrcode
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django_otp.plugins.otp_totp.models import TOTPDevice


class Command(BaseCommand):
    help = "Enroll a staff authenticator. Scan the private QR code in a trusted terminal."

    def add_arguments(self, parser):
        parser.add_argument("username")

    def handle(self, *args, **options):
        if not sys.stdin.isatty() or not self.stdout.isatty():
            raise CommandError("Use a private, interactive terminal.")
        user = get_user_model().objects.filter(
            username=options["username"], is_active=True, is_staff=True
        ).first()
        if not user:
            raise CommandError("No matching active staff member.")
        device = TOTPDevice(user=user, name="Authenticator", confirmed=False)
        qr = qrcode.QRCode(border=2)
        qr.add_data(device.config_url)
        qr.print_ascii(tty=True)
        token = getpass.getpass("Code from your authenticator: ")
        with transaction.atomic():
            if not device.verify_token(token):
                raise CommandError("Incorrect code. Enrollment cancelled.")
            device.confirmed = True
            device.save()
        self.stdout.write("Enrolled. Use the next code to sign in.")
