from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("estado-bd/", views.estado_bd, name="estado_bd"),
    path("estudiantes/", views.estudiante_lista, name="estudiante_lista"),
    path("estudiantes/nuevo/", views.estudiante_nuevo, name="estudiante_nuevo"),
    path("estudiantes/buscar/", views.estudiante_buscar, name="estudiante_buscar"),
    path("estudiantes/<int:pk>/", views.estudiante_detalle, name="estudiante_detalle"),
    path("estudiantes/<int:pk>/editar/", views.estudiante_editar, name="estudiante_editar"),
    path("estudiantes/<int:pk>/eliminar/", views.estudiante_eliminar, name="estudiante_eliminar"),
    path("prestamos/", views.prestamo_lista, name="prestamo_lista"),
    path("prestamos/nuevo/", views.prestamo_nuevo, name="prestamo_nuevo"),
    path("prestamos/<int:pk>/devolver/", views.prestamo_devolver, name="prestamo_devolver"),
]
