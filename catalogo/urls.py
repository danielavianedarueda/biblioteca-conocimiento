from django.urls import path

from . import views

urlpatterns = [
    path("", views.libro_lista, name="libro_lista"),
    path("nuevo/", views.libro_nuevo, name="libro_nuevo"),
    path("<int:pk>/editar/", views.libro_editar, name="libro_editar"),
    path("<int:pk>/eliminar/", views.libro_eliminar, name="libro_eliminar"),
    path("disponibilidad/", views.disponibilidad, name="disponibilidad"),
]
