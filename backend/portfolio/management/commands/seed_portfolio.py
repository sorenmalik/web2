import json
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from portfolio.models import Entry, Page, Profile, Work


class Command(BaseCommand):
    help = "Initialize an empty portfolio from the existing site's approved content."

    @transaction.atomic
    def handle(self, *args, **options):
        data = json.loads(Path(__file__).with_name("initial.json").read_text(encoding="utf-8"))
        # The singleton is also the initialization marker. A later restart must
        # never recreate a work the owner removed or overwrite a renamed entry.
        _, created = Profile.objects.get_or_create(pk=1, defaults=data["profile"])
        if not created:
            self.stdout.write("Existing portfolio left unchanged.")
            return
        for slug, (title, description) in data["pages"].items():
            Page.objects.get_or_create(
                slug=slug,
                defaults={"title": title, "description": description},
            )
        for section, entries in data["sections"].items():
            if Entry.objects.filter(section=section).exists():
                continue
            for index, row in enumerate(entries, start=1):
                Entry.objects.create(section=section, position=index, published=True, **row)
        for kind, items in data["work"].items():
            if Work.objects.filter(kind=kind).exists():
                continue
            for index, item in enumerate(items, start=1):
                Work.objects.create(
                    kind=kind,
                    title=item["title"],
                    description=item["description"],
                    position=index,
                    bundled_image=item["image"],
                    bundled_video=item.get("video", ""),
                    published=True,
                )
        self.stdout.write(self.style.SUCCESS("Portfolio initialized."))
