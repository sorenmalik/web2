"""Private object and database storage for portfolio uploads."""
from tempfile import SpooledTemporaryFile

from django.conf import settings
from django.core.files import File
from django.core.files.storage import Storage
from django.db import connection, transaction
from django.db.models import Sum
from django.urls import reverse
from storages.backends.s3 import S3Storage


class PortfolioObjectStorage(S3Storage):
    def url(self, name):
        return reverse("uploaded-file", kwargs={"name": name})

    def read_object(self, name, *, headers_only=False, byte_range=None):
        client = self.connection.meta.client
        if headers_only:
            return client.head_object(Bucket=self.bucket_name, Key=name)
        range_option = {"Range": byte_range} if byte_range else {}
        return client.get_object(Bucket=self.bucket_name, Key=name, **range_option)


class PortfolioDatabaseStorage(Storage):
    """Persist uploads in the private database schema without a local volume."""

    PART_SIZE = 512 * 1024

    def url(self, name):
        return reverse("uploaded-file", kwargs={"name": name})

    def exists(self, name):
        from .models import StoredMedia

        return StoredMedia.objects.filter(pk=name).exists()

    def size(self, name):
        from .models import StoredMedia

        size = StoredMedia.objects.filter(pk=name).values_list("size", flat=True).first()
        if size is None:
            raise FileNotFoundError(name)
        return size

    @transaction.atomic
    def _save(self, name, content):
        from .models import MediaPart, StoredMedia

        if connection.vendor == "postgresql":
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_xact_lock(%s)", [0x776562326D656469])
        used = StoredMedia.objects.aggregate(total=Sum("size", default=0))["total"]
        if used + content.size > settings.MEDIA_DATABASE_QUOTA:
            raise OSError("The portfolio's media storage limit has been reached.")
        item = StoredMedia.objects.create(name=name, size=content.size)
        content.seek(0)
        offset = 0
        order = 0
        pending = []
        while part := content.read(self.PART_SIZE):
            pending.append(MediaPart(media=item, order=order, content=part))
            offset += len(part)
            order += 1
            if len(pending) == 8:
                MediaPart.objects.bulk_create(pending)
                pending.clear()
        if pending:
            MediaPart.objects.bulk_create(pending)
        if offset != content.size:
            raise OSError("The uploaded size changed during transfer.")
        return name

    def delete(self, name):
        from .models import StoredMedia

        StoredMedia.objects.filter(pk=name).delete()

    def _open(self, name, mode="rb"):
        if mode != "rb":
            raise ValueError("Published media is opened in binary read mode.")
        result = self.read_object(name)
        stream = SpooledTemporaryFile(max_size=self.PART_SIZE, mode="w+b")
        try:
            for part in result["Parts"]:
                stream.write(part)
            stream.seek(0)
            return File(stream, name)
        except BaseException:
            stream.close()
            raise

    def read_object(self, name, *, headers_only=False, byte_range=None):
        size = self.size(name)
        if headers_only:
            return {"ContentLength": size}
        start, end = 0, size - 1
        if byte_range:
            start, end = map(int, byte_range.removeprefix("bytes=").split("-"))
        return {
            "Parts": self._parts(name, start, end),
            "ContentLength": end - start + 1,
            "ContentRange": f"bytes {start}-{end}/{size}" if byte_range else None,
        }

    def _parts(self, name, start, end):
        from .models import MediaPart

        parts = MediaPart.objects.filter(
            media_id=name, order__range=(start // self.PART_SIZE, end // self.PART_SIZE)
        ).order_by("order").values_list("order", "content")
        for index, data in parts.iterator(chunk_size=4):
            offset = index * self.PART_SIZE
            yield bytes(data[max(0, start - offset):end - offset + 1])
