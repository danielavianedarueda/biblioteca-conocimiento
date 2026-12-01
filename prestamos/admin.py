from django.contrib import admin

from .models import Estudiante, Prestamo


@admin.register(Estudiante)
class EstudianteAdmin(admin.ModelAdmin):
    list_display = ("matricula", "nombre", "carrera")
    search_fields = ("matricula", "nombre")


@admin.register(Prestamo)
class PrestamoAdmin(admin.ModelAdmin):
    list_display = (
        "libro", "estudiante", "fecha_prestamo", "fecha_limite", "estado", "estado_devolucion",
    )
    list_filter = ("estado", "estado_devolucion")
    search_fields = ("estudiante__matricula", "estudiante__nombre", "libro__titulo")
