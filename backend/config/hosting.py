"""Runtime configuration for the managed PostgreSQL and media services."""
from base64 import b64decode
from binascii import Error as Base64Error
from os import getenv
from urllib.parse import unquote, urlsplit

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db.backends.signals import connection_created
from django.dispatch import receiver


def deployment_secret():
    key = getenv("DJANGO_SECRET_KEY")
    seed = getenv("DJANGO_SECRET_SEED")
    if key or not seed:
        return key
    try:
        decoded = b64decode(seed, altchars=b"-_", validate=True)
    except (Base64Error, ValueError):
        raise ImproperlyConfigured("DJANGO_SECRET_SEED must be a base64-encoded random value.") from None
    if len(decoded) < 32:
        raise ImproperlyConfigured("DJANGO_SECRET_SEED must contain at least 32 random bytes.")
    return decoded.hex()


def managed_postgres(url):
    # Do not attach a credential-bearing URL to any configuration error.
    try:
        parts = urlsplit(url)
        if not (
            parts.scheme in {"postgres", "postgresql"} and parts.hostname
            and parts.username and parts.password and parts.path.lstrip("/")
            and not parts.fragment
        ):
            raise ValueError
        return {
            "NAME": unquote(parts.path.lstrip("/")),
            "USER": unquote(parts.username),
            "PASSWORD": unquote(parts.password),
            "HOST": parts.hostname,
            "PORT": parts.port or 5432,
        }
    except ValueError:
        raise ImproperlyConfigured("Set DATABASE_URL to a PostgreSQL connection URI.") from None


@receiver(connection_created)
def use_private_namespace(sender, connection, **kwargs):
    schema = settings.POSTGRES_SCHEMA
    if connection.vendor == "postgresql" and schema:
        with connection.cursor() as cursor:
            cursor.execute(f"SET search_path TO {connection.ops.quote_name(schema)}")
