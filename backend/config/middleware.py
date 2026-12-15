from ipaddress import ip_address

from django.conf import settings
from django.http import HttpResponseBadRequest, JsonResponse


class RequestBoundary:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.get_host()
        if settings.TRUST_PROXY or settings.VERCEL:
            # Only enable behind an isolated proxy that overwrites these headers.
            try:
                request.META["REMOTE_ADDR"] = str(ip_address(request.headers["X-Real-IP"]))
            except (ValueError, KeyError):
                return HttpResponseBadRequest()
        limit = 64 * 1024 if request.path.startswith("/api/") else (4 if settings.VERCEL else 110) * 1024 * 1024
        try:
            if int(request.META.get("CONTENT_LENGTH") or 0) > limit:
                return JsonResponse({"detail": "Request too large."}, status=413)
        except ValueError:
            return HttpResponseBadRequest()
        response = self.get_response(request)
        if request.path.startswith(("/admin/", "/account/")):
            response["Content-Security-Policy"] = (
                "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
                "object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
            )
            response["Cache-Control"] = "private, no-store"
        return response
