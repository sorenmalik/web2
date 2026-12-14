"""Serve only files referenced by content visible to the current viewer."""
import re
from pathlib import Path

from botocore.exceptions import BotoCoreError, ClientError
from django.core.files.storage import default_storage
from django.db.models import Q
from django.http import FileResponse, Http404, HttpResponse, StreamingHttpResponse
from django.utils.http import content_disposition_header
from django.views.decorators.http import require_safe

from .models import Profile, Work
from .storage import PortfolioDatabaseStorage, PortfolioObjectStorage


MEDIA_TYPES = {
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".webp": "image/webp", ".pdf": "application/pdf", ".mp4": "video/mp4",
}


def can_access(request, name):
    if Profile.objects.filter(Q(portrait=name) | Q(cv=name)).exists():
        return True
    items = Work.objects.filter(Q(image=name) | Q(video=name))
    if request.user.is_active and request.user.is_staff and request.user.has_perm("portfolio.view_work"):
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


def byte_bounds(header, size):
    match = re.fullmatch(r"bytes=(\d{0,12})-(\d{0,12})", header)
    if match and any(match.groups()):
        first, last = match.groups()
        start = int(first) if first else max(0, size - int(last))
        end = min(int(last), size - 1) if first and last else size - 1
        if start <= end:
            return start, end
    return None


def unavailable_range(size):
    return HttpResponse(status=416, headers={"Content-Range": f"bytes */{size}"})


def local_response(name, extension, range_header):
    if not default_storage.exists(name):
        raise Http404
    if not range_header:
        return FileResponse(
            default_storage.open(name), content_type=MEDIA_TYPES[extension],
            as_attachment=extension == ".pdf",
        )

    size = default_storage.size(name)
    bounds = byte_bounds(range_header, size)
    if not bounds:
        return unavailable_range(size)
    start, end = bounds
    stream = default_storage.open(name, "rb")
    stream.seek(start)
    length = end - start + 1
    return StreamingHttpResponse(
        chunks(stream, length), status=206, content_type=MEDIA_TYPES[extension],
        headers={"Content-Length": str(length), "Content-Range": f"bytes {start}-{end}/{size}"},
    )


def stream_object(result, status, content_type):
    if "Parts" in result:
        return StreamingHttpResponse(result["Parts"], status=status, content_type=content_type)
    return FileResponse(result["Body"], status=status, content_type=content_type)


def object_response(request, name, extension, range_header):
    # Let the object store read a requested video range instead of downloading
    # the full object to the web service's ephemeral disk.
    content_type = MEDIA_TYPES[extension]
    read = default_storage.read_object
    try:
        if request.method == "HEAD":
            result = read(name, headers_only=True)
            response = HttpResponse(content_type=content_type)
        elif range_header:
            size = read(name, headers_only=True)["ContentLength"]
            bounds = byte_bounds(range_header, size)
            if not bounds:
                return unavailable_range(size)
            start, end = bounds
            result = read(name, byte_range=f"bytes={start}-{end}")
            expected_range = f"bytes {start}-{end}/{size}"
            if result.get("ContentRange") != expected_range:
                if "Body" in result:
                    result["Body"].close()
                return HttpResponse(status=502)
            response = stream_object(result, 206, content_type)
            response["Content-Range"] = expected_range
        else:
            result = read(name)
            response = stream_object(result, 200, content_type)
    except ClientError as error:
        if error.response["Error"]["Code"] in {"404", "NoSuchKey", "NotFound"}:
            raise Http404 from None
        return HttpResponse(status=503)
    except FileNotFoundError:
        raise Http404 from None
    except BotoCoreError:
        return HttpResponse(status=503)
    response["Content-Length"] = str(result["ContentLength"])
    if extension == ".pdf":
        response["Content-Disposition"] = content_disposition_header(True, Path(name).name)
    return response


@require_safe
def uploaded_file(request, name):
    if not re.fullmatch(r"(profile|work)/[0-9a-f]{32}\.(png|jpe?g|webp|pdf|mp4)", name):
        raise Http404
    if not can_access(request, name):
        raise Http404
    extension = Path(name).suffix
    range_header = (
        request.headers.get("Range") if extension == ".mp4" and request.method == "GET" else None
    )
    if isinstance(default_storage, (PortfolioDatabaseStorage, PortfolioObjectStorage)):
        response = object_response(request, name, extension, range_header)
    else:
        response = local_response(name, extension, range_header)
    if extension == ".mp4" and response.status_code < 300:
        response["Accept-Ranges"] = "bytes"
    response["Cache-Control"] = "private, no-store"
    response["Content-Security-Policy"] = "default-src 'none'; sandbox"
    return response
