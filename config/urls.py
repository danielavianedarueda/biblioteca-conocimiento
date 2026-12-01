from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("cuenta/", include("django.contrib.auth.urls")),
    path("libros/", include("catalogo.urls")),
    path("", include("prestamos.urls")),
]
