"""Single public read model shared by all 12 portfolio pages."""

from rest_framework import status
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
    renderer_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response

from .models import Entry, Page, Profile, SocialLink, Work


def asset(request, upload, bundled):
    # Bundled assets resolve against the storefront. Uploads live on the API host.
    return request.build_absolute_uri(upload.url) if upload else bundled


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
@renderer_classes([JSONRenderer])
def content(request):
    profile = Profile.objects.first()
    if profile is None:
        return Response(
            {"detail": "Portfolio content unavailable."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    pages = {page.slug: [page.title, page.description] for page in Page.objects.all()}
    sections = {name: [] for name in Entry.SECTIONS}
    for entry in Entry.objects.filter(published=True):
        sections[entry.section].append({
            "title": entry.title,
            "focus": entry.focus,
            "detail": entry.detail,
        })

    galleries = {"project": [], "edit": []}
    for item in Work.objects.filter(published=True):
        galleries[item.kind].append({
            "title": item.title,
            "description": item.description,
            "image": asset(request, item.image, item.bundled_image),
            "video": asset(request, item.video, item.bundled_video),
            "url": item.url,
            "technologies": item.technologies,
        })

    return Response({
        "profile": {
            "name": profile.name,
            "bio": profile.bio,
            "roles": [profile.role_line_1, profile.role_line_2],
            "portrait": asset(request, profile.portrait, "art/soren.webp"),
            "cv": asset(request, profile.cv, "Soren-Rezaee-CV.pdf"),
            "github": profile.github,
            "university": profile.university,
        },
        "pages": pages,
        "sections": sections,
        "projects": galleries["project"],
        "edits": galleries["edit"],
        "socials": list(SocialLink.objects.filter(published=True).values("title", "url")),
    })
