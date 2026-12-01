from datetime import date, timedelta

from django.db import models

from catalogo.models import Libro


class Estudiante(models.Model):
    matricula = models.CharField(max_length=15, unique=True)
    nombre = models.CharField(max_length=150)
    carrera = models.CharField(max_length=100)
    correo = models.EmailField(blank=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return f"{self.nombre} ({self.matricula})"


class Prestamo(models.Model):
    class Estado(models.TextChoices):
        ACTIVO = "ACTIVO", "Activo"
        DEVUELTO = "DEVUELTO", "Devuelto"
        VENCIDO = "VENCIDO", "Vencido"

    class EstadoDevolucion(models.TextChoices):
        BUENO = "BUENO", "Buen estado"
        MALO = "MALO", "Mal estado"

    LIMITE_ACTIVOS = 3
    DIAS_PRESTAMO = 7      # plazo sugerido por omisión (el bibliotecario puede cambiarlo)
    DIAS_MAXIMOS = 60      # plazo máximo que se permite fijar en un préstamo
    DIAS_AVISO = 2         # días antes del vencimiento en que se muestra la alerta

    estudiante = models.ForeignKey(Estudiante, on_delete=models.PROTECT, related_name="prestamos")
    libro = models.ForeignKey(Libro, on_delete=models.PROTECT, related_name="prestamos")
    fecha_prestamo = models.DateField()
    fecha_limite = models.DateField()
    fecha_devolucion = models.DateField(null=True, blank=True)
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.ACTIVO)
    estado_devolucion = models.CharField(
        max_length=10, choices=EstadoDevolucion.choices, blank=True, default=""
    )
    observaciones_devolucion = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        ordering = ["-fecha_prestamo"]

    def __str__(self):
        return f"{self.libro.titulo} -> {self.estudiante.matricula} ({self.estado})"

    # ---- vencimiento y alertas -------------------------------------------------
    @property
    def esta_vencido(self):
        return self.estado != self.Estado.DEVUELTO and self.fecha_limite < date.today()

    @property
    def dias_retraso(self):
        referencia = self.fecha_devolucion if self.estado == self.Estado.DEVUELTO else date.today()
        if not referencia:
            return 0
        return max((referencia - self.fecha_limite).days, 0)

    @property
    def dias_para_vencer(self):
        if self.estado == self.Estado.DEVUELTO:
            return None
        return (self.fecha_limite - date.today()).days

    @property
    def por_vencer(self):
        dias = self.dias_para_vencer
        return dias is not None and 0 <= dias <= self.DIAS_AVISO

    @property
    def aviso(self):
        """Texto corto de alerta para mostrar junto a la fecha límite."""
        dias = self.dias_para_vencer
        if dias is None:
            return ""
        if dias < 0:
            return f"Vencido hace {-dias} día(s)"
        if dias == 0:
            return "Vence hoy"
        if dias <= self.DIAS_AVISO:
            return "Vence mañana" if dias == 1 else f"Vence en {dias} días"
        return ""

    @property
    def etiqueta_estado(self):
        if self.esta_vencido:
            return "Vencido"
        if self.por_vencer:
            return "Por vencer"
        return self.get_estado_display()

    @property
    def clase_estado(self):
        if self.esta_vencido:
            return "danger"
        if self.estado == self.Estado.DEVUELTO:
            return "ok"
        return "warn" if self.por_vencer else "info"

    # ---- estado en que se recibió el libro -------------------------------------
    @property
    def devuelto_en_mal_estado(self):
        return self.estado == self.Estado.DEVUELTO and self.estado_devolucion == self.EstadoDevolucion.MALO

    # ---- consultas reutilizables -----------------------------------------------
    @classmethod
    def abiertos(cls):
        return cls.objects.exclude(estado=cls.Estado.DEVUELTO)

    @classmethod
    def vencidos_qs(cls):
        return cls.abiertos().filter(fecha_limite__lt=date.today())

    @classmethod
    def por_vencer_qs(cls):
        hoy = date.today()
        return cls.abiertos().filter(
            fecha_limite__gte=hoy, fecha_limite__lte=hoy + timedelta(days=cls.DIAS_AVISO)
        )

    @classmethod
    def marcar_vencidos(cls):
        return cls.objects.filter(
            estado=cls.Estado.ACTIVO, fecha_limite__lt=date.today()
        ).update(estado=cls.Estado.VENCIDO)
