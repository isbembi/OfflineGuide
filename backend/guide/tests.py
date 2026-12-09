from django.contrib.gis.geos import MultiPolygon, Point, Polygon
from django.test import TestCase
from django.utils import timezone

from .models import Location, Region


class SyncEndpointTests(TestCase):
    def setUp(self):
        square = Polygon(((76, 42), (79, 42), (79, 43), (76, 43), (76, 42)))
        self.region = Region.objects.create(
            slug="issyk-kul", name="Issyk-Kul", boundary=MultiPolygon(square)
        )
        self.karakol = Location.objects.create(
            region=self.region, name="Karakol", category="settlement",
            point=Point(78.39, 42.49), status="published",
        )
        self.draft = Location.objects.create(
            region=self.region, name="Draft place", category="other",
            point=Point(77.0, 42.5),
        )

    def get(self, since=0):
        response = self.client.get("/api/v1/sync/", {"region": "issyk-kul", "since": since})
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_first_download_returns_published_only(self):
        data = self.get()
        names = [loc["name"] for loc in data["changed"]["locations"]]
        self.assertEqual(names, ["Karakol"])

    def test_update_returns_only_changed_records(self):
        cursor = self.get()["cursor"]
        self.assertEqual(self.get(cursor)["changed"]["locations"], [])
        self.karakol.description = "Updated"
        self.karakol.save()
        ids = [loc["id"] for loc in self.get(cursor)["changed"]["locations"]]
        self.assertEqual(ids, [self.karakol.id])

    def test_deleted_record_is_reported(self):
        cursor = self.get()["cursor"]
        self.karakol.deleted_at = timezone.now()
        self.karakol.save()
        data = self.get(cursor)
        self.assertEqual(data["changed"]["locations"], [])
        self.assertIn(self.karakol.id, data["deleted"]["locations"])

    def test_unknown_region_returns_404(self):
        response = self.client.get("/api/v1/sync/", {"region": "nowhere"})
        self.assertEqual(response.status_code, 404)