from datetime import date, timedelta

from django.core.management.base import BaseCommand

from catalogo.models import Libro
from prestamos.models import Estudiante, Prestamo


LIBROS = [
    ("000-DEMO-0001", "Libro de demostración 1", "Autor Ficticio", 3),
    ("000-DEMO-0002", "Libro de demostración 2", "Autora Ficticia", 1),
    ("000-DEMO-0003", "Introducción a las bases de datos (demo)", "Autor Ficticio", 4),
    ("000-DEMO-0004", "Ingeniería de software aplicada (demo)", "Autora Ficticia", 2),
    ("000-DEMO-0005", "Redes de computadoras (demo)", "Autor Ficticio", 3),
    ("000-DEMO-0006", "Estructuras de datos (demo)", "Autora Ficticia", 2),
]

ESTUDIANTES = [
    ("DEMO0001", "Estudiante Ficticio Uno", "demo1@example.com"),
    ("DEMO0002", "Estudiante Ficticio Dos", "demo2@example.com"),
    ("DEMO0003", "Estudiante Ficticio Tres", "demo3@example.com"),
    ("DEMO0004", "Estudiante Ficticio Cuatro", "demo4@example.com"),
]


class Command(BaseCommand):
    help = "Carga (o restablece) datos ficticios de demostración, no son personas ni registros reales."

    def handle(self, *args, **options):
        libros = {}
        for isbn, titulo, autor, total in LIBROS:
            libros[isbn], _ = Libro.objects.get_or_create(
                isbn=isbn,
                defaults={"titulo": titulo, "autor": autor, "ejemplares_totales": total, "ejemplares_disponibles": total},
            )
        estudiantes = {}
        for matricula, nombre, correo in ESTUDIANTES:
            estudiantes[matricula], _ = Estudiante.objects.get_or_create(
                matricula=matricula,
                defaults={"nombre": nombre, "carrera": "Carrera de demostración", "correo": correo},
            )

        hoy = date.today()
        # (matrícula, ISBN, fecha préstamo, fecha límite, fecha devolución, estado, estado devolución, observaciones)
        movimientos = [
            ("DEMO0001", "000-DEMO-0001", hoy, hoy + timedelta(days=7), None, Prestamo.Estado.ACTIVO, "", ""),
            ("DEMO0002", "000-DEMO-0003", hoy - timedelta(days=10), hoy - timedelta(days=3), None, Prestamo.Estado.VENCIDO, "", ""),
            ("DEMO0003", "000-DEMO-0004", hoy - timedelta(days=5), hoy + timedelta(days=1), None, Prestamo.Estado.ACTIVO, "", ""),
            ("DEMO0004", "000-DEMO-0005", hoy - timedelta(days=12), hoy - timedelta(days=5), hoy - timedelta(days=6),
             Prestamo.Estado.DEVUELTO, Prestamo.EstadoDevolucion.MALO, "Portada rota y hojas sueltas (demo)"),
        ]
        for matricula, isbn, f_prestamo, f_limite, f_devolucion, estado, est_dev, obs in movimientos:
            valores = {
                "fecha_prestamo": f_prestamo,
                "fecha_limite": f_limite,
                "fecha_devolucion": f_devolucion,
                "estado": estado,
                "estado_devolucion": est_dev,
                "observaciones_devolucion": obs,
            }
            existente = Prestamo.objects.filter(
                estudiante=estudiantes[matricula], libro=libros[isbn]
            ).first()
            if existente:
                # restablece el préstamo de demostración para que las alertas sigan visibles
                for campo, valor in valores.items():
                    setattr(existente, campo, valor)
                existente.save()
            else:
                Prestamo.objects.create(
                    estudiante=estudiantes[matricula], libro=libros[isbn], **valores
                )

        for libro in libros.values():
            abiertos = libro.prestamos.exclude(estado=Prestamo.Estado.DEVUELTO).count()
            libro.ejemplares_disponibles = max(libro.ejemplares_totales - abiertos, 0)
            libro.save(update_fields=["ejemplares_disponibles"])

        self.stdout.write(self.style.SUCCESS("Datos ficticios de demostración cargados."))
