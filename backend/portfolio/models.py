"""Portfolio data and the upload boundary for the staff-only CMS."""

from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator, URLValidator
from django.db import models
from PIL import Image
from pypdf import PdfReader
from pypdf.errors import PyPdfError

web_url = URLValidator(schemes=["http", "https"])


def upload_path(instance, filename):
    """Do not publish the original file name or overwrite a cached asset."""
    return f"{instance._meta.model_name}/{uuid4().hex}{Path(filename).suffix.lower()}"


def check_size(file, limit_mb):
    if settings.MEDIA_UPLOAD_LIMIT_MB:
        limit_mb = min(limit_mb, settings.MEDIA_UPLOAD_LIMIT_MB)
    if not 0 < file.size <= limit_mb * 1024 * 1024:
        raise ValidationError(f"Choose a nonempty file up to {limit_mb} MB.")
    if settings.MEDIA_DATABASE_STORAGE:
        used = StoredMedia.objects.aggregate(total=models.Sum("size", default=0))["total"]
        if used + file.size > settings.MEDIA_DATABASE_QUOTA:
            raise ValidationError("There is not enough room left for this upload.")


def validate_image(file):
    if getattr(file, "_committed", False):
        return
    check_size(file, 8)
    formats = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG", ".webp": "WEBP"}
    expected = formats.get(Path(file.name).suffix.lower())
    try:
        file.seek(0)
        with Image.open(file, formats=list(set(formats.values()))) as image:
            if image.format != expected or image.width * image.height > 20_000_000:
                raise ValidationError("Use a PNG, JPEG or WebP image up to 20 megapixels.")
            image.verify()
    except (OSError, ValueError, Image.DecompressionBombError, SyntaxError) as exc:
        raise ValidationError("Choose a valid PNG, JPEG or WebP image.") from exc
    finally:
        file.seek(0)


def validate_pdf(file):
    if getattr(file, "_committed", False):
        return
    check_size(file, 5)
    try:
        file.seek(0)
        if Path(file.name).suffix.lower() != ".pdf" or file.read(5) != b"%PDF-":
            raise ValidationError("Choose a PDF document.")
        file.seek(0)
        pdf = PdfReader(file, strict=True)
        if pdf.is_encrypted or not 1 <= len(pdf.pages) <= 50:
            raise ValidationError("Use an unencrypted PDF with 1 to 50 pages.")
        catalog = pdf.root_object
        names = catalog.get("/Names")
        if (any(key in catalog for key in ("/OpenAction", "/AA", "/AcroForm"))
                or (names and any(key in names.get_object() for key in ("/JavaScript", "/EmbeddedFiles")))
                or any("/AA" in page for page in pdf.pages)):
            raise ValidationError("Use a plain PDF without automatic actions, forms or attachments.")
    except (PyPdfError, ValueError, OSError, KeyError, TypeError, AttributeError, IndexError) as exc:
        raise ValidationError("Choose a readable PDF document.") from exc
    finally:
        file.seek(0)


def validate_mp4(file):
    """Check the MP4 container without loading a video into memory."""
    if getattr(file, "_committed", False):
        return
    check_size(file, settings.MEDIA_VIDEO_LIMIT_MB)
    error = ValidationError("Choose a complete MP4 video.")
    if Path(file.name).suffix.lower() != ".mp4":
        raise error
    offset, total = 0, file.size
    found = set()
    try:
        # Each ISO media box starts with its total byte length and a four-byte type.
        for _ in range(4096):
            file.seek(offset)
            header = file.read(8)
            if len(header) != 8:
                raise error
            size, kind = int.from_bytes(header[:4], "big"), header[4:]
            minimum = 8
            if size == 1:
                size = int.from_bytes(file.read(8), "big")
                minimum = 16
            elif not size:
                size = total - offset
            if size < minimum or offset + size > total:
                raise error
            if offset == 0 and (kind != b"ftyp" or size < minimum + 8):
                raise error
            if size > minimum:
                found.add(kind)
            offset += size
            if offset == total:
                break
        if offset != total or not {b"moov", b"mdat"} <= found:
            raise error
    finally:
        file.seek(0)


class Profile(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    name = models.CharField(max_length=100)
    bio = models.TextField(max_length=500)
    role_line_1 = models.CharField(max_length=100)
    role_line_2 = models.CharField(max_length=100)
    university = models.CharField(max_length=180)
    github = models.URLField(validators=[web_url])
    portrait = models.ImageField(upload_to=upload_path, validators=[validate_image], blank=True)
    cv = models.FileField("CV (PDF)", upload_to=upload_path, validators=[validate_pdf], blank=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(id=1), name="one_profile")]

    def __str__(self):
        return self.name


class Page(models.Model):
    ROUTES = {
        "index": "Home", "about": "About", "education": "Education",
        "engineering": "Engineering", "development": "Development", "skills": "Skills",
        "projects": "Projects", "editing": "Editing", "journey": "Journey",
        "hobbies": "Hobbies", "languages": "Languages", "contact": "Contact",
    }
    slug = models.SlugField(primary_key=True, choices=ROUTES)
    title = models.CharField(max_length=100)
    description = models.TextField(max_length=600)

    def __str__(self):
        return self.title


class OrderedContent(models.Model):
    title = models.CharField(max_length=150)
    position = models.PositiveIntegerField(default=0)
    published = models.BooleanField(default=False)

    class Meta:
        abstract = True
        ordering = ["position", "pk"]

    def __str__(self):
        return self.title


class Entry(OrderedContent):
    SECTIONS = {
        "degrees": "Education", "skills": "Programming languages", "research": "Research",
        "journey": "Journey", "hobbies": "Hobbies", "languages": "Languages",
        "development": "Development", "about": "Home introduction",
    }
    section = models.CharField(max_length=20, choices=SECTIONS)
    focus = models.CharField(max_length=150, blank=True)
    detail = models.TextField(max_length=1500, blank=True)

    class Meta(OrderedContent.Meta):
        verbose_name_plural = "entries"


class Work(OrderedContent):
    kind = models.CharField(max_length=10, choices={"project": "Web project", "edit": "Edit"})
    description = models.TextField(max_length=1500)
    image = models.ImageField(upload_to=upload_path, validators=[validate_image], blank=True)
    video = models.FileField(upload_to=upload_path, validators=[validate_mp4], blank=True)
    url = models.URLField(blank=True, validators=[web_url])
    technologies = models.CharField(max_length=250, blank=True)
    bundled_image = models.CharField(
        max_length=100, blank=True, editable=False,
        validators=[RegexValidator(r"\Awork/[a-z0-9-]+\.webp\Z")],
    )
    bundled_video = models.CharField(
        max_length=100, blank=True, editable=False,
        validators=[RegexValidator(r"\Awork/[a-z0-9-]+\.mp4\Z")],
    )

    def clean(self):
        super().clean()
        if not self.image and not self.bundled_image:
            raise ValidationError({"image": "Add a cover image for this work."})


class SocialLink(OrderedContent):
    url = models.URLField(validators=[web_url])


class OwnerSetupLink(models.Model):
    """The current invitation for initial owner enrollment."""

    key = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    digest = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, editable=False)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(key=1), name="one_owner_setup")]


class StoredMedia(models.Model):
    name = models.CharField(max_length=100, primary_key=True)
    size = models.PositiveBigIntegerField()


class MediaPart(models.Model):
    media = models.ForeignKey(StoredMedia, on_delete=models.CASCADE)
    order = models.PositiveIntegerField()
    content = models.BinaryField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["media", "order"], name="unique_media_part")]
