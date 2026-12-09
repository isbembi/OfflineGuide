from django.contrib.gis import admin

from .models import Hotel, Location, Region, Route, RouteStop


@admin.register(Region)
class RegionAdmin(admin.GISModelAdmin):
    list_display = ["name", "slug", "map_pack_version"]
    prepopulated_fields = {"slug": ["name"]}


@admin.register(Location)
class LocationAdmin(admin.GISModelAdmin):
    list_display = ["name", "category", "region", "status", "rev"]
    list_filter = ["region", "category", "status"]
    search_fields = ["name"]


class RouteStopInline(admin.TabularInline):
    model = RouteStop
    extra = 1
    autocomplete_fields = ["location"]


@admin.register(Route)
class RouteAdmin(admin.GISModelAdmin):
    list_display = ["name", "difficulty", "region", "status", "rev"]
    list_filter = ["region", "difficulty", "status"]
    inlines = [RouteStopInline]


@admin.register(Hotel)
class HotelAdmin(admin.GISModelAdmin):
    list_display = ["name", "region", "is_sponsored", "sponsored_until", "status", "rev"]
    list_filter = ["region", "is_sponsored", "status"]
    autocomplete_fields = ["nearest_location"]