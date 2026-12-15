"""Serialize migrations and idempotent seeds across simultaneous deployments."""
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = "Prepare the production schema and seed approved content under a deployment lock."

    def handle(self, *args, **options):
        locked = connection.vendor == "postgresql"
        with connection.cursor() as cursor:
            if locked:
                cursor.execute("SELECT pg_advisory_lock(%s)", [0x776562326465706C])
            try:
                call_command("prepare_database")
                call_command("migrate", interactive=False)
                call_command("seed_portfolio")
                call_command("seed_owner_link")
            finally:
                if locked:
                    cursor.execute("SELECT pg_advisory_unlock(%s)", [0x776562326465706C])
