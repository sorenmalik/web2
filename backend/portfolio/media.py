"""Only serve files still referenced by content visible to this request."""
import re
from pathlib import Path

from django.core.files.storage import default_storage
from django.db.models import Q
from django.http import FileResponse, Http404, HttpResponse, StreamingHttpResponse
from django.views.decorators.http import require_safe

from .models import Profile, Work


def can_access(request, name):
    if Profile.objects.filter(Q(portrait=name) | Q(cv=name)).exists():
        return True
    items = Work.objects.filter(Q(image=name) | Q(video=name))
    if request.user.is_staff and request.user.is_verified() and request.user.has_perm("portfolio.view_work"):
        return items.exists()
    return items.filter(published=True).exists()


def chunks(stream, count):
    with stream:
        while count:
            block = stream.read(min(65536, count))
            if not block:
                break
            yield block
            count -= len(block)


def video_range(name, header):
    size = default_storage.size(name)
    match = re.fullmatch(r"bytes=(\d{0,12})-(\d{0,12})", header)
    if match and any(match.groups()):
        first, last = match.groups()
        start = int(first) if first else max(0, size - int(last))
        end = min(int(last), size - 1) if first and last else size - 1
        if start <= end:
            stream = default_storage.open(name, "rb")
            stream.seek(start)
            response = StreamingHttpResponse(
                chunks(stream, end - start + 1), status=206, content_type="video/mp4"
            )
            response["Content-Length"] = str(end - start + 1)
            response["Content-Range"] = f"bytes {start}-{end}/{size}"
            response["Accept-Ranges"] = "bytes"
            return response
    return HttpResponse(status=416, headers={"Content-Range": f"bytes */{size}"})


@require_safe
def uploaded_file(request, name):
    if not re.fullmatch(r"(profile|work)/[0-9a-f]{32}\.(png|jpe?g|webp|pdf|mp4)", name):
        raise Http404
    if not can_access(request, name) or not default_storage.exists(name):
        raise Http404
    extension = Path(name).suffix
    if extension == ".mp4" and request.headers.get("Range"):
        response = video_range(name, request.headers["Range"])
    else:
        response = FileResponse(default_storage.open(name), as_attachment=extension == ".pdf")
        if extension == ".mp4":
            response["Accept-Ranges"] = "bytes"
    response["Cache-Control"] = "private, no-store"
    response["Content-Security-Policy"] = "default-src 'none'; sandbox"
    return response
