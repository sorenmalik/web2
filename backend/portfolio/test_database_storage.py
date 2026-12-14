from unittest.mock import patch

from django.core.files.base import ContentFile
from django.core.files.storage import storages
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import StoredMedia, Work
from .storage import PortfolioDatabaseStorage


@override_settings(
    STORAGES={
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
        "default": {"BACKEND": "portfolio.storage.PortfolioDatabaseStorage"},
    },
    MEDIA_DATABASE_STORAGE=True,
)
class DatabaseMediaTests(TestCase):
    name = "work/" + "f" * 32 + ".mp4"

    def test_video_range_across_multiple_parts(self):
        data = b"0123456789"
        with patch.object(PortfolioDatabaseStorage, "PART_SIZE", 4):
            stored = storages["default"]
            stored.save(self.name, ContentFile(data))
            Work.objects.create(title="Published edit", kind="edit", video=self.name, published=True)
            response = self.client.get(
                reverse("uploaded-file", args=[self.name]), headers={"Range": "bytes=2-8"},
            )
            self.assertEqual(response.status_code, 206)
            self.assertEqual(response["Content-Range"], "bytes 2-8/10")
            self.assertEqual(b"".join(response.streaming_content), data[2:9])

    def test_unpublished_media_is_not_served(self):
        storages["default"].save(self.name, ContentFile(b"draft"))
        Work.objects.create(title="Draft", kind="edit", video=self.name)
        self.assertEqual(self.client.get(reverse("uploaded-file", args=[self.name])).status_code, 404)

    @override_settings(MEDIA_DATABASE_QUOTA=4)
    def test_quota_preserves_existing_content(self):
        stored = storages["default"]
        stored.save(self.name, ContentFile(b"1234"))
        with self.assertRaisesRegex(OSError, "storage limit"):
            stored.save("work/" + "a" * 32 + ".mp4", ContentFile(b"5"))
        self.assertEqual(StoredMedia.objects.count(), 1)
