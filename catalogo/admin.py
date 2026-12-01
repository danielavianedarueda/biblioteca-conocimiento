from django.contrib import admin

from .models import Libro


@admin.register(Libro)
class LibroAdmin(admin.ModelAdmin):
    list_display = ("titulo", "autor", "isbn", "ejemplares_totales", "ejemplares_disponibles")
    search_fields = ("titulo", "autor", "isbn")
