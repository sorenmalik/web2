from io import BytesIO

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from PIL import Image
from pypdf import PdfWriter

from .models import (
    Profile,
    SocialLink,
    Work,
    upload_path,
    validate_image,
    validate_mp4,
    validate_pdf,
)


def png(filename):
    stream = BytesIO()
    Image.new("RGB", (3, 3)).save(stream, "PNG")
    return SimpleUploadedFile(filename, stream.getvalue())


def resume(password=None):
    document = PdfWriter()
    document.add_blank_page(width=100, height=100)
    if password:
        document.encrypt(password)
    stream = BytesIO()
    document.write(stream)
    return SimpleUploadedFile("resume.pdf", stream.getvalue())


class UploadTests(SimpleTestCase):
    def test_valid_files_are_rewound_for_storage(self):
        for file, validate in ((png("face.png"), validate_image), (resume(), validate_pdf)):
            validate(file)
            self.assertEqual(file.tell(), 0)

    def test_extension_alone_is_not_enough(self):
        for name, validate in [
            ("pic.png", validate_image),
            ("cv.pdf", validate_pdf),
            ("clip.mp4", validate_mp4),
        ]:
            with self.subTest(name=name), self.assertRaises(ValidationError):
                validate(SimpleUploadedFile(name, b"invalid file"))

    def test_image_must_match_its_extension(self):
        for name in ("picture.jpg", "picture.svg", "picture.png.html"):
            with self.subTest(name=name), self.assertRaises(ValidationError):
                validate_image(png(name))

    def test_large_and_encrypted_files_are_rejected(self):
        with self.assertRaises(ValidationError):
            validate_pdf(resume(password="test"))
        for file, validate, limit in (
            (resume(), validate_pdf, 5),
            (png("pic.png"), validate_image, 8),
            (SimpleUploadedFile("clip.mp4", b""), validate_mp4, 100),
        ):
            file.size = limit * 1024 * 1024 + 1
            with self.subTest(limit=limit), self.assertRaisesMessage(ValidationError, "MB"):
                validate(file)

    def test_video_requires_metadata_data_and_complete_boxes(self):
        def box(name, value):
            return (len(value) + 8).to_bytes(4, "big") + name + value

        header = box(b"ftyp", b"isom\x00\x00\x00\x00")
        metadata = box(b"moov", b"metadata")
        payload = box(b"mdat", b"payload")
        complete = header + metadata + payload
        file = SimpleUploadedFile("clip.mp4", complete)
        validate_mp4(file)
        self.assertEqual(file.tell(), 0)
        for data in (header, header + payload, header + metadata, complete[:-3]):
            with self.subTest(data=data), self.assertRaises(ValidationError):
                validate_mp4(SimpleUploadedFile("clip.mp4", data))

    def test_storage_uses_unique_names_without_personal_information(self):
        first = upload_path(Profile(), "private-resume.PDF")
        self.assertRegex(first, r"^profile/[a-f0-9]{32}\.pdf$")
        self.assertNotEqual(first, upload_path(Profile(), "private-resume.PDF"))

    def test_cover_required_and_only_web_links_accepted(self):
        with self.assertRaises(ValidationError):
            Work().clean()
        work = Work(kind="project", title="Example", description="Description", image=png("a.png"))
        work.full_clean()
        for url in ("ftp://example.com/page", "javascript:alert(1)"):
            with self.subTest(url=url), self.assertRaises(ValidationError):
                SocialLink(title="Link", url=url).full_clean()
