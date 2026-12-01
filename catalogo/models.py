from django.db import models


class Libro(models.Model):
    isbn = models.CharField(max_length=20, unique=True)
    titulo = models.CharField(max_length=200)
    autor = models.CharField(max_length=150)
    ejemplares_totales = models.PositiveIntegerField(default=1)
    ejemplares_disponibles = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["titulo"]

    def __str__(self):
        return f"{self.titulo} ({self.isbn})"

    @property
    def disponible(self):
        return self.ejemplares_disponibles > 0

    @property
    def ejemplares_prestados(self):
        return self.ejemplares_totales - self.ejemplares_disponibles
