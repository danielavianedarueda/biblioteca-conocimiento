from .models import Prestamo


def alertas_prestamos(request):
    """Datos para el aviso de vencimientos que se muestra en todas las pantallas del personal."""
    usuario = getattr(request, "user", None)
    if usuario is None or not usuario.is_authenticated:
        return {}
    return {
        "alerta_vencidos": Prestamo.vencidos_qs().count(),
        "alerta_por_vencer": Prestamo.por_vencer_qs().count(),
        "dias_aviso": Prestamo.DIAS_AVISO,
    }
