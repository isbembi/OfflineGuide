from django.contrib import admin
from django.urls import path

from guide.views import sync

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/sync/", sync),
]