from django.db.models import Max
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Hotel, Location, Region, Route, SyncedModel

PUBLISHED = SyncedModel.Status.PUBLISHED


def visible(qs):
    """Records the phone should have: published and not deleted."""
    return qs.filter(status=PUBLISHED, deleted_at__isnull=True)


def gone(qs):
    """Records the phone must remove: deleted or unpublished."""
    return qs.exclude(status=PUBLISHED, deleted_at__isnull=True)


def location_json(o):
    return {
        "id": o.id, "rev": o.rev,
        "name": o.name, "name_ru": o.name_ru,
        "description": o.description, "description_ru": o.description_ru,
        "category": o.category,
        "lat": o.point.y, "lng": o.point.x,
        "elevation_m": o.elevation_m,
        "source": o.source, "license": o.license,
    }


def route_json(o):
    return {
        "id": o.id, "rev": o.rev,
        "name": o.name, "name_ru": o.name_ru,
        "description": o.description, "description_ru": o.description_ru,
        "difficulty": o.difficulty,
        "length_km": float(o.length_km) if o.length_km is not None else None,
        "duration_h": float(o.duration_h) if o.duration_h is not None else None,
        "ascent_m": o.ascent_m,
        "track": [list(c) for c in o.track.coords],
        "stops": [s.location_id for s in o.stops.all()],
    }


def hotel_json(o):
    today = timezone.localdate()
    sponsored = o.is_sponsored and (o.sponsored_until is None or o.sponsored_until >= today)
    return {
        "id": o.id, "rev": o.rev, "name": o.name,
        "lat": o.point.y, "lng": o.point.x,
        "nearest_location_id": o.nearest_location_id,
        "phone": o.phone, "website": o.website,
        "price_from_kgs": o.price_from_kgs,
        "is_sponsored": sponsored,
    }


@api_view(["GET"])
def sync(request):
    region = get_object_or_404(Region, slug=request.query_params.get("region"))
    try:
        since = int(request.query_params.get("since", 0))
    except ValueError:
        return Response({"error": "since must be an integer"}, status=400)

    result = {
        "region": {
            "slug": region.slug, "name": region.name,
            "map_pack_url": region.map_pack_url,
            "map_pack_version": region.map_pack_version,
        },
        "changed": {}, "deleted": {},
    }
    cursor = since
    for key, model, to_json in (
        ("locations", Location, location_json),
        ("routes", Route, route_json),
        ("hotels", Hotel, hotel_json),
    ):
        qs = model.objects.filter(region=region, rev__gt=since)
        if model is Route:
            qs = qs.prefetch_related("stops")
        result["changed"][key] = [to_json(o) for o in visible(qs)]
        result["deleted"][key] = list(gone(qs).values_list("id", flat=True))
        top = qs.aggregate(m=Max("rev"))["m"]
        if top is not None and top > cursor:
            cursor = top

    result["cursor"] = cursor
    return Response(result)