from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase, override_settings

from config.middleware import RequestBoundary
from .models import check_size


@override_settings(VERCEL=True, TRUST_PROXY=False, ALLOWED_HOSTS=["testserver"])
class VercelBoundaryTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.boundary = RequestBoundary(lambda request: HttpResponse(request.META["REMOTE_ADDR"]))

    def test_edge_client_address_is_used_for_rate_limits(self):
        request = self.factory.get("/api/content/", HTTP_X_REAL_IP="203.0.113.7", REMOTE_ADDR="10.0.0.1")
        self.assertEqual(self.boundary(request).content, b"203.0.113.7")

    def test_missing_or_malformed_client_address_is_rejected(self):
        for address in (None, "203.0.113.7, 10.0.0.1", "bad"):
            headers = {"HTTP_X_REAL_IP": address} if address else {}
            self.assertEqual(self.boundary(self.factory.get("/api/content/", **headers)).status_code, 400)

    def test_large_admin_body_rejected_before_parsing(self):
        request = self.factory.post("/admin/portfolio/work/add/", HTTP_X_REAL_IP="203.0.113.7")
        request.META["CONTENT_LENGTH"] = str(4 * 1024 * 1024 + 1)
        self.assertEqual(self.boundary(request).status_code, 413)

    @override_settings(MEDIA_UPLOAD_LIMIT_MB=3, MEDIA_DATABASE_STORAGE=False)
    def test_limits_apply_to_every_upload_type(self):
        file = SimpleUploadedFile("example", b"x")
        file.size = 3 * 1024 * 1024 + 1
        for limit in (5, 8, 47):
            with self.subTest(limit=limit), self.assertRaisesMessage(ValidationError, "3 MB"):
                check_size(file, limit)
