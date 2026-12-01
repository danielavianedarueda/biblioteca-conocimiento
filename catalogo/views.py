from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, ProtectedError
from django.shortcuts import get_object_or_404, redirect, render

from .forms import LibroForm
from .models import Libro
from .utils import paginar


def _buscar(request):
    q = request.GET.get("q", "").strip()
    libros = Libro.objects.all()
    if q:
        libros = libros.filter(
            Q(titulo__icontains=q) | Q(autor__icontains=q) | Q(isbn__icontains=q)
        )
    return libros, q


def disponibilidad(request):
    libros, q = _buscar(request)
    solo = request.GET.get("solo") == "1"
    if solo:
        libros = libros.filter(ejemplares_disponibles__gt=0)
    pagina, qs = paginar(request, libros, 12)
    return render(
        request,
        "catalogo/disponibilidad.html",
        {"pagina": pagina, "q": q, "solo": solo, "qs": qs},
    )


@login_required
def libro_lista(request):
    libros, q = _buscar(request)
    pagina, qs = paginar(request, libros, 12)
    return render(request, "catalogo/libro_lista.html", {"pagina": pagina, "q": q, "qs": qs})


@login_required
def libro_nuevo(request):
    form = LibroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        libro = form.save()
        messages.success(request, f"Libro «{libro.titulo}» registrado.")
        return redirect("libro_lista")
    return render(request, "catalogo/libro_form.html", {"form": form, "titulo": "Nuevo libro"})


@login_required
def libro_editar(request, pk):
    libro = get_object_or_404(Libro, pk=pk)
    form = LibroForm(request.POST or None, instance=libro)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Libro actualizado.")
        return redirect("libro_lista")
    return render(request, "catalogo/libro_form.html", {"form": form, "titulo": "Editar libro"})


@login_required
def libro_eliminar(request, pk):
    libro = get_object_or_404(Libro, pk=pk)
    if request.method == "POST":
        try:
            libro.delete()
            messages.success(request, "Libro eliminado.")
        except ProtectedError:
            messages.error(request, "No se puede eliminar: el libro tiene préstamos registrados.")
        return redirect("libro_lista")
    return render(
        request,
        "confirmar_eliminar.html",
        {"objeto": libro, "volver": "libro_lista", "tipo": "libro"},
    )
