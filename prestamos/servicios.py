from datetime import date, timedelta

from django.core.exceptions import ValidationError
from django.db import transaction

from catalogo.models import Libro

from .models import Prestamo


def validar_plazo(fecha_limite):
    """Valida la fecha límite que fija el bibliotecario (no pasada y dentro del plazo máximo)."""
    hoy = date.today()
    if fecha_limite < hoy:
        raise ValidationError("La fecha límite no puede ser anterior a hoy.")
    maxima = hoy + timedelta(days=Prestamo.DIAS_MAXIMOS)
    if fecha_limite > maxima:
        raise ValidationError(
            f"El plazo máximo de préstamo es de {Prestamo.DIAS_MAXIMOS} días "
            f"(hasta el {maxima:%d/%m/%Y})."
        )


def registrar_prestamo(estudiante, libro, fecha_limite):
    Prestamo.marcar_vencidos()
    with transaction.atomic():
        libro = Libro.objects.select_for_update().get(pk=libro.pk)
        abiertos = Prestamo.objects.filter(estudiante=estudiante).exclude(
            estado=Prestamo.Estado.DEVUELTO
        )
        if libro.ejemplares_disponibles < 1:
            raise ValidationError("No hay ejemplares disponibles de este libro.")
        if abiertos.filter(estado=Prestamo.Estado.VENCIDO).exists():
            raise ValidationError(
                "El estudiante tiene préstamos vencidos y debe devolverlos antes de solicitar otro."
            )
        if abiertos.count() >= Prestamo.LIMITE_ACTIVOS:
            raise ValidationError(
                f"El estudiante ya tiene {Prestamo.LIMITE_ACTIVOS} préstamos activos (límite permitido)."
            )
        if abiertos.filter(libro=libro).exists():
            raise ValidationError("El estudiante ya tiene prestado un ejemplar de este libro.")
        validar_plazo(fecha_limite)
        prestamo = Prestamo.objects.create(
            estudiante=estudiante,
            libro=libro,
            fecha_prestamo=date.today(),
            fecha_limite=fecha_limite,
            estado=Prestamo.Estado.ACTIVO,
        )
        libro.ejemplares_disponibles -= 1
        libro.save(update_fields=["ejemplares_disponibles"])
        return prestamo


def registrar_devolucion(prestamo_id, estado_devolucion, observaciones=""):
    """Registra la devolución indicando en qué estado se recibió el libro."""
    if estado_devolucion not in Prestamo.EstadoDevolucion.values:
        raise ValidationError("Indica en qué estado se recibió el libro (buen estado o mal estado).")
    observaciones = (observaciones or "").strip()
    if estado_devolucion == Prestamo.EstadoDevolucion.MALO and not observaciones:
        raise ValidationError("Describe brevemente el daño cuando el libro se recibe en mal estado.")
    with transaction.atomic():
        prestamo = Prestamo.objects.select_for_update().get(pk=prestamo_id)
        if prestamo.estado == Prestamo.Estado.DEVUELTO:
            raise ValidationError("Este préstamo ya fue devuelto.")
        prestamo.fecha_devolucion = date.today()
        prestamo.estado = Prestamo.Estado.DEVUELTO
        prestamo.estado_devolucion = estado_devolucion
        prestamo.observaciones_devolucion = observaciones[:255]
        prestamo.save(
            update_fields=[
                "fecha_devolucion", "estado", "estado_devolucion", "observaciones_devolucion",
            ]
        )
        libro = Libro.objects.select_for_update().get(pk=prestamo.libro_id)
        libro.ejemplares_disponibles = min(
            libro.ejemplares_totales, libro.ejemplares_disponibles + 1
        )
        libro.save(update_fields=["ejemplares_disponibles"])
        return prestamo
