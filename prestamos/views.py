from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Count, Q, ProtectedError, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from catalogo.models import Libro
from catalogo.utils import paginar

from .forms import DevolucionForm, EstudianteForm, PrestamoForm
from .models import Estudiante, Prestamo
from .servicios import registrar_devolucion, registrar_prestamo


def estado_bd(request):
    html = (
        "<h1>Consulta técnica E1</h1>"
        f"<p>Libros registrados: {Libro.objects.count()}</p>"
        f"<p>Estudiantes registrados: {Estudiante.objects.count()}</p>"
        f"<p>Préstamos registrados: {Prestamo.objects.count()}</p>"
    )
    return HttpResponse(html)


@login_required
def dashboard(request):
    Prestamo.marcar_vencidos()
    abiertos = Prestamo.abiertos()
    contexto = {
        "total_titulos": Libro.objects.count(),
        "ejemplares_disponibles": Libro.objects.aggregate(t=Sum("ejemplares_disponibles"))["t"] or 0,
        "total_estudiantes": Estudiante.objects.count(),
        "activos": abiertos.filter(estado=Prestamo.Estado.ACTIVO).count(),
        "vencidos": abiertos.filter(estado=Prestamo.Estado.VENCIDO).count(),
        "por_vencer": Prestamo.por_vencer_qs().count(),
        "lista_vencidos": Prestamo.vencidos_qs()
        .select_related("estudiante", "libro")
        .order_by("fecha_limite")[:5],
        "lista_por_vencer": Prestamo.por_vencer_qs()
        .select_related("estudiante", "libro")
        .order_by("fecha_limite")[:5],
        "mal_estado": Prestamo.objects.filter(
            estado=Prestamo.Estado.DEVUELTO, estado_devolucion=Prestamo.EstadoDevolucion.MALO
        )
        .select_related("estudiante", "libro")
        .order_by("-fecha_devolucion", "-id")[:5],
        "recientes": Prestamo.objects.select_related("estudiante", "libro").order_by("-fecha_prestamo", "-id")[:6],
        "mas_prestados": Libro.objects.annotate(n=Count("prestamos")).filter(n__gt=0).order_by("-n")[:5],
    }
    return render(request, "dashboard.html", contexto)


@login_required
def estudiante_lista(request):
    q = request.GET.get("q", "").strip()
    matricula = request.GET.get("matricula", "").strip()
    estudiantes = Estudiante.objects.annotate(
        abiertos=Count("prestamos", filter=~Q(prestamos__estado=Prestamo.Estado.DEVUELTO))
    ).order_by("nombre")
    if matricula:
        exacto = Estudiante.objects.filter(matricula__iexact=matricula).first()
        if exacto:
            return redirect("estudiante_detalle", pk=exacto.pk)
        messages.warning(request, f"No existe ningún estudiante con la matrícula «{matricula}». Se muestran coincidencias parciales.")
        estudiantes = estudiantes.filter(matricula__icontains=matricula)
    if q:
        estudiantes = estudiantes.filter(
            Q(nombre__icontains=q) | Q(matricula__icontains=q) | Q(carrera__icontains=q)
        )
    pagina, qs = paginar(request, estudiantes, 12)
    return render(
        request,
        "prestamos/estudiante_lista.html",
        {"pagina": pagina, "q": q, "matricula": matricula, "qs": qs},
    )


@login_required
def estudiante_detalle(request, pk):
    Prestamo.marcar_vencidos()
    estudiante = get_object_or_404(Estudiante, pk=pk)
    prestamos = estudiante.prestamos.select_related("libro").order_by("-fecha_prestamo", "-id")
    abiertos = [p for p in prestamos if p.estado != Prestamo.Estado.DEVUELTO]
    contexto = {
        "estudiante": estudiante,
        "prestamos": prestamos,
        "abiertos": len(abiertos),
        "vencidos": sum(1 for p in abiertos if p.esta_vencido),
        "por_vencer": sum(1 for p in abiertos if p.por_vencer),
        "limite": Prestamo.LIMITE_ACTIVOS,
    }
    return render(request, "prestamos/estudiante_detalle.html", contexto)


@login_required
def estudiante_buscar(request):
    """Consulta rápida por matrícula (la usa el formulario de préstamo para confirmar al alumno)."""
    matricula = request.GET.get("matricula", "").strip()
    if not matricula:
        return JsonResponse({"encontrado": False, "mensaje": ""})
    estudiante = Estudiante.objects.filter(matricula__iexact=matricula).first()
    if not estudiante:
        return JsonResponse({"encontrado": False, "mensaje": "No existe un estudiante con esa matrícula."})
    Prestamo.marcar_vencidos()
    abiertos = estudiante.prestamos.exclude(estado=Prestamo.Estado.DEVUELTO)
    n_abiertos = abiertos.count()
    n_vencidos = abiertos.filter(estado=Prestamo.Estado.VENCIDO).count()
    if n_vencidos:
        mensaje, puede = f"Tiene {n_vencidos} préstamo(s) vencido(s): debe devolverlos antes de pedir otro.", False
    elif n_abiertos >= Prestamo.LIMITE_ACTIVOS:
        mensaje, puede = f"Ya tiene {n_abiertos} préstamos abiertos (límite {Prestamo.LIMITE_ACTIVOS}).", False
    else:
        mensaje, puede = f"Puede solicitar préstamos ({n_abiertos} abierto(s) de {Prestamo.LIMITE_ACTIVOS}).", True
    return JsonResponse(
        {
            "encontrado": True,
            "nombre": estudiante.nombre,
            "carrera": estudiante.carrera,
            "abiertos": n_abiertos,
            "vencidos": n_vencidos,
            "puede": puede,
            "mensaje": mensaje,
        }
    )


@login_required
def estudiante_nuevo(request):
    form = EstudianteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        e = form.save()
        messages.success(request, f"Estudiante {e.nombre} registrado.")
        return redirect("estudiante_lista")
    return render(request, "prestamos/estudiante_form.html", {"form": form, "titulo": "Nuevo estudiante"})


@login_required
def estudiante_editar(request, pk):
    estudiante = get_object_or_404(Estudiante, pk=pk)
    form = EstudianteForm(request.POST or None, instance=estudiante)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Estudiante actualizado.")
        return redirect("estudiante_lista")
    return render(request, "prestamos/estudiante_form.html", {"form": form, "titulo": "Editar estudiante"})


@login_required
def estudiante_eliminar(request, pk):
    estudiante = get_object_or_404(Estudiante, pk=pk)
    if request.method == "POST":
        try:
            estudiante.delete()
            messages.success(request, "Estudiante eliminado.")
        except ProtectedError:
            messages.error(request, "No se puede eliminar: el estudiante tiene préstamos registrados.")
        return redirect("estudiante_lista")
    return render(
        request,
        "confirmar_eliminar.html",
        {"objeto": estudiante, "volver": "estudiante_lista", "tipo": "estudiante"},
    )


@login_required
def prestamo_lista(request):
    Prestamo.marcar_vencidos()
    estado = request.GET.get("estado", "")
    q = request.GET.get("q", "").strip()
    prestamos = Prestamo.objects.select_related("estudiante", "libro").order_by("-fecha_prestamo", "-id")
    if estado in Prestamo.Estado.values:
        prestamos = prestamos.filter(estado=estado)
    elif estado == "POR_VENCER":
        prestamos = Prestamo.por_vencer_qs().select_related("estudiante", "libro").order_by("fecha_limite", "id")
    elif estado == "MAL_ESTADO":
        prestamos = prestamos.filter(
            estado=Prestamo.Estado.DEVUELTO, estado_devolucion=Prestamo.EstadoDevolucion.MALO
        )
    if q:
        prestamos = prestamos.filter(
            Q(estudiante__nombre__icontains=q)
            | Q(estudiante__matricula__icontains=q)
            | Q(libro__titulo__icontains=q)
            | Q(libro__isbn__icontains=q)
        )
    pagina, qs = paginar(request, prestamos, 12)
    filtros = list(Prestamo.Estado.choices) + [
        ("POR_VENCER", f"Por vencer (próximos {Prestamo.DIAS_AVISO} días)"),
        ("MAL_ESTADO", "Devueltos en mal estado"),
    ]
    return render(
        request,
        "prestamos/prestamo_lista.html",
        {"pagina": pagina, "q": q, "estado": estado, "qs": qs, "estados": filtros},
    )


@login_required
def prestamo_nuevo(request):
    inicial = {"libro": request.GET.get("libro"), "matricula": request.GET.get("matricula", "")}
    form = PrestamoForm(request.POST if request.method == "POST" else None, initial=inicial)
    if request.method == "POST" and form.is_valid():
        try:
            p = registrar_prestamo(
                form.cleaned_data["estudiante"],
                form.cleaned_data["libro"],
                form.cleaned_data["fecha_limite"],
            )
        except ValidationError as error:
            form.add_error(None, error.message)
        else:
            messages.success(
                request,
                f"Préstamo registrado: «{p.libro.titulo}» para {p.estudiante.nombre}, "
                f"fecha límite {p.fecha_limite:%d/%m/%Y}.",
            )
            return redirect("prestamo_lista")
    return render(
        request,
        "prestamos/prestamo_form.html",
        {"form": form, "dias_maximos": Prestamo.DIAS_MAXIMOS},
    )


@login_required
def prestamo_devolver(request, pk):
    prestamo = get_object_or_404(Prestamo.objects.select_related("estudiante", "libro"), pk=pk)
    if prestamo.estado == Prestamo.Estado.DEVUELTO:
        messages.error(request, "Este préstamo ya fue devuelto.")
        return redirect("prestamo_lista")
    destino = request.POST.get("next") or request.GET.get("next") or "prestamo_lista"
    if destino != "prestamo_lista" and not url_has_allowed_host_and_scheme(
        destino, allowed_hosts={request.get_host()}
    ):
        destino = "prestamo_lista"
    form = DevolucionForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            p = registrar_devolucion(
                pk, form.cleaned_data["estado_devolucion"], form.cleaned_data["observaciones"]
            )
        except ValidationError as error:
            form.add_error(None, error.message)
        else:
            if p.devuelto_en_mal_estado:
                messages.warning(
                    request,
                    f"Devolución registrada: «{p.libro.titulo}» se recibió en MAL ESTADO ({p.observaciones_devolucion}).",
                )
            elif p.dias_retraso:
                messages.warning(
                    request,
                    f"Devolución registrada en buen estado, con {p.dias_retraso} día(s) de retraso: «{p.libro.titulo}».",
                )
            else:
                messages.success(request, f"Devolución registrada en buen estado: «{p.libro.titulo}».")
            return redirect(destino)
    return render(
        request,
        "prestamos/devolucion_form.html",
        {"form": form, "prestamo": prestamo, "next": destino if destino != "prestamo_lista" else ""},
    )
