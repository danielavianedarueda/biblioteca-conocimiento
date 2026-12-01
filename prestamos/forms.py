from datetime import date, timedelta

from django import forms

from catalogo.forms import EstiloMixin
from catalogo.models import Libro

from .models import Estudiante, Prestamo
from .servicios import validar_plazo


class EstudianteForm(EstiloMixin, forms.ModelForm):
    class Meta:
        model = Estudiante
        fields = ["matricula", "nombre", "carrera", "correo"]
        labels = {
            "matricula": "Matrícula",
            "nombre": "Nombre completo",
            "carrera": "Carrera",
            "correo": "Correo electrónico (opcional)",
        }


class PrestamoForm(EstiloMixin, forms.Form):
    matricula = forms.CharField(
        label="Matrícula del estudiante",
        max_length=15,
        widget=forms.TextInput(
            attrs={"placeholder": "Escribe la matrícula", "autocomplete": "off", "autofocus": True}
        ),
    )
    libro = forms.ModelChoiceField(queryset=Libro.objects.none(), label="Libro")
    fecha_limite = forms.DateField(
        label="Fecha límite de devolución (plazo máximo que fija el bibliotecario)",
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.estudiante = None
        self.fields["libro"].empty_label = "Selecciona un libro"
        self.fields["libro"].queryset = Libro.objects.filter(ejemplares_disponibles__gt=0)
        self.fields["libro"].label_from_instance = (
            lambda l: f"{l.titulo} — {l.ejemplares_disponibles} disponible(s)"
        )
        hoy = date.today()
        self.fields["fecha_limite"].initial = hoy + timedelta(days=Prestamo.DIAS_PRESTAMO)
        self.fields["fecha_limite"].widget.attrs["min"] = hoy.isoformat()
        self.fields["fecha_limite"].widget.attrs["max"] = (
            hoy + timedelta(days=Prestamo.DIAS_MAXIMOS)
        ).isoformat()

    def clean_matricula(self):
        matricula = self.cleaned_data["matricula"].strip()
        try:
            self.estudiante = Estudiante.objects.get(matricula__iexact=matricula)
        except Estudiante.DoesNotExist:
            raise forms.ValidationError(f"No existe ningún estudiante con la matrícula «{matricula}».")
        return matricula

    def clean_fecha_limite(self):
        fecha = self.cleaned_data["fecha_limite"]
        validar_plazo(fecha)  # lanza ValidationError si está en el pasado o excede el máximo
        return fecha

    def clean(self):
        datos = super().clean()
        if self.estudiante is not None:
            datos["estudiante"] = self.estudiante
        return datos


class DevolucionForm(forms.Form):
    estado_devolucion = forms.ChoiceField(
        label="¿En qué estado se recibió el libro?",
        choices=Prestamo.EstadoDevolucion.choices,
        widget=forms.RadioSelect,
        error_messages={"required": "Indica en qué estado se recibió el libro."},
    )
    observaciones = forms.CharField(
        label="Observaciones (obligatorias si se recibe en mal estado)",
        required=False,
        max_length=255,
        widget=forms.Textarea(
            attrs={
                "class": "control",
                "rows": 3,
                "placeholder": "Ejemplo: páginas sueltas, portada rota, texto subrayado…",
            }
        ),
    )

    def clean(self):
        datos = super().clean()
        if (
            datos.get("estado_devolucion") == Prestamo.EstadoDevolucion.MALO
            and not (datos.get("observaciones") or "").strip()
        ):
            self.add_error("observaciones", "Describe brevemente el daño del libro.")
        return datos
