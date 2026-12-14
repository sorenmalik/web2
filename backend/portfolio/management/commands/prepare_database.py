from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = "Create the private schema before running migrations on a managed database."

    def handle(self, *args, **options):
        schema = settings.POSTGRES_SCHEMA
        if not schema:
            return
        if connection.vendor != "postgresql":
            raise CommandError("A private PostgreSQL schema requires a PostgreSQL connection.")
        with connection.cursor() as cursor:
            cursor.execute("SELECT to_regnamespace(%s)", [schema])
            if cursor.fetchone()[0] is None:
                cursor.execute(f"CREATE SCHEMA IF NOT EXISTS {connection.ops.quote_name(schema)}")
