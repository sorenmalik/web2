from io import BytesIO

from botocore.config import Config
from botocore.response import StreamingBody
from botocore.stub import ANY, Stubber
from django.core.files.base import ContentFile
from django.core.files.storage import storages
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Work


@override_settings(
    STORAGES={
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
        "default": {
            "BACKEND": "portfolio.storage.PortfolioObjectStorage",
            "OPTIONS": {
                "endpoint_url": "https://object-storage.example.test",
                "region_name": "eu-central-1",
                "bucket_name": "web2-media",
                "access_key": "test-key",
                "secret_key": "test-secret",
                "file_overwrite": False,
                "client_config": Config(request_checksum_calculation="when_required"),
            },
        },
    },
)
class PrivateMediaTests(TestCase):
    video = "work/" + "a" * 32 + ".mp4"
    photo = "work/" + "b" * 32 + ".webp"

    @classmethod
    def setUpTestData(cls):
        cls.work = Work.objects.create(
            title="Test edit", description="Remote media fixture", kind="edit",
            image=cls.photo, video=cls.video, published=True,
        )

    def request_details(self, key):
        return {"Bucket": "web2-media", "Key": key}

    def test_metadata_never_exposes_a_bucket_url(self):
        self.assertEqual(self.work.image.url, reverse("uploaded-file", args=[self.photo]))

    def test_published_video_streams_the_requested_range_from_storage(self):
        client = storages["default"].connection.meta.client
        data = b"234"
        details = self.request_details(self.video)
        with Stubber(client) as storage:
            storage.add_response("head_object", {"ContentLength": 10}, details)
            storage.add_response(
                "get_object", {
                    "ContentLength": len(data), "ContentRange": "bytes 2-4/10",
                    "Body": StreamingBody(BytesIO(data), len(data)),
                },
                {**details, "Range": "bytes=2-4"},
            )
            response = self.client.get(
                reverse("uploaded-file", args=[self.video]), headers={"Range": "bytes=2-4"}
            )
            self.assertEqual(response.status_code, 206)
            self.assertEqual(response["Content-Range"], "bytes 2-4/10")
            self.assertEqual(b"".join(response.streaming_content), data)
            storage.assert_no_pending_responses()

    def test_upload_writes_to_the_private_bucket(self):
        files = storages["default"]
        with Stubber(files.connection.meta.client) as storage:
            details = self.request_details(self.photo)
            storage.add_client_error("head_object", "404", http_status_code=404, expected_params=details)
            storage.add_response("put_object", {}, {
                **details, "Body": ANY, "ContentType": "image/webp",
            })
            self.assertEqual(files.save(self.photo, ContentFile(b"upload")), self.photo)
            storage.assert_no_pending_responses()

    def test_head_reads_metadata_without_a_get(self):
        client = storages["default"].connection.meta.client
        with Stubber(client) as storage:
            storage.add_response("head_object", {"ContentLength": 23}, self.request_details(self.photo))
            response = self.client.head(reverse("uploaded-file", args=[self.photo]))
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response["Content-Length"], "23")
            self.assertEqual(response.content, b"")
            storage.assert_no_pending_responses()

    def test_draft_does_not_query_the_bucket(self):
        Work.objects.filter(pk=self.work.pk).update(published=False)
        with Stubber(storages["default"].connection.meta.client):
            response = self.client.get(reverse("uploaded-file", args=[self.photo]))
        self.assertEqual(response.status_code, 404)
