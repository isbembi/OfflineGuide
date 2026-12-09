from django.contrib.gis.db import models
from django.db import connection


def next_rev():
    """Next number from one global sequence: every saved record gets a newer rev."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT nextval('guide_rev_seq')")
        return cursor.fetchone()[0]


class SyncedModel(models.Model):
    """Common fields for everything the app downloads."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"

    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    rev = models.BigIntegerField(default=0, db_index=True, editable=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        self.rev = next_rev()
        super().save(*args, **kwargs)


class Region(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=200)
    boundary = models.MultiPolygonField(srid=4326)
    map_pack_url = models.URLField(blank=True)
    map_pack_version = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.name


class Location(SyncedModel):
    class Category(models.TextChoices):
        PEAK = "peak", "Peak"
        PASS = "pass", "Pass"
        LAKE = "lake", "Lake"
        GORGE = "gorge", "Gorge"
        WATERFALL = "waterfall", "Waterfall"
        VIEWPOINT = "viewpoint", "Viewpoint"
        SETTLEMENT = "settlement", "Village / town"
        OTHER = "other", "Other"

    region = models.ForeignKey(Region, on_delete=models.PROTECT, related_name="locations")
    name = models.CharField(max_length=200)
    category = models.CharField(max_length=20, choices=Category.choices)
    description = models.TextField(blank=True)
    name_ru = models.CharField(max_length=200, blank=True)
    description_ru = models.TextField(blank=True)
    point = models.PointField(srid=4326)
    elevation_m = models.IntegerField(null=True, blank=True)
    source = models.CharField(max_length=100, default="manual")
    license = models.CharField(max_length=100, default="original")

    def __str__(self):
        return self.name


class Route(SyncedModel):
    class Difficulty(models.TextChoices):
        EASY = "easy", "Easy"
        MEDIUM = "medium", "Medium"
        HARD = "hard", "Hard"

    region = models.ForeignKey(Region, on_delete=models.PROTECT, related_name="routes")
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    name_ru = models.CharField(max_length=200, blank=True)
    description_ru = models.TextField(blank=True)
    track = models.LineStringField(srid=4326)
    difficulty = models.CharField(max_length=10, choices=Difficulty.choices)
    length_km = models.DecimalField(max_digits=6, decimal_places=1, null=True, blank=True)
    duration_h = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    ascent_m = models.IntegerField(null=True, blank=True)

    def __str__(self):
        return self.name


class RouteStop(models.Model):
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name="stops")
    location = models.ForeignKey(Location, on_delete=models.PROTECT)
    order = models.PositiveIntegerField()

    class Meta:
        ordering = ["order"]
        unique_together = [("route", "order")]


class Hotel(SyncedModel):
    region = models.ForeignKey(Region, on_delete=models.PROTECT, related_name="hotels")
    name = models.CharField(max_length=200)
    point = models.PointField(srid=4326)
    nearest_location = models.ForeignKey(
        Location, on_delete=models.SET_NULL, null=True, blank=True, related_name="hotels"
    )
    phone = models.CharField(max_length=50, blank=True)
    website = models.URLField(blank=True)
    price_from_kgs = models.PositiveIntegerField(null=True, blank=True)
    is_sponsored = models.BooleanField(default=False)
    sponsored_until = models.DateField(null=True, blank=True)

    def __str__(self):
        return self.name