from django import forms

from .models import Libro


class EstiloMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs.setdefault("class", "control")


class LibroForm(EstiloMixin, forms.ModelForm):
    class Meta:
        model = Libro
        fields = ["isbn", "titulo", "autor", "ejemplares_totales"]
        labels = {
            "isbn": "ISBN o código",
            "titulo": "Título",
            "autor": "Autor",
            "ejemplares_totales": "Ejemplares totales",
        }

    def _abiertos(self):
        if not self.instance.pk:
            return 0
        return self.instance.prestamos.exclude(estado="DEVUELTO").count()

    def clean_ejemplares_totales(self):
        total = self.cleaned_data["ejemplares_totales"]
        if total < 1:
            raise forms.ValidationError("Debe existir al menos un ejemplar.")
        abiertos = self._abiertos()
        if total < abiertos:
            raise forms.ValidationError(
                f"Hay {abiertos} ejemplares prestados; el total no puede ser menor."
            )
        return total

    def save(self, commit=True):
        libro = super().save(commit=False)
        libro.ejemplares_disponibles = libro.ejemplares_totales - self._abiertos()
        if commit:
            libro.save()
        return libro
