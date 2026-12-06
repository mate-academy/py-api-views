from django.contrib import admin
from django.urls import path, include
from rest_framework import routers
from cinema.views import MovieViewSet

router = routers.DefaultRouter()
router.register("movies", MovieViewSet)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/cinema/", include("cinema.urls", namespace="cinema")),
    path("api/cinema/", include(router.urls)),
]
