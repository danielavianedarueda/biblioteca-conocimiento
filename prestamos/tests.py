from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from catalogo.models import Libro

from .models import Estudiante, Prestamo
from .servicios import registrar_devolucion, registrar_prestamo

BUENO = Prestamo.EstadoDevolucion.BUENO
MALO = Prestamo.EstadoDevolucion.MALO


class ReglasDePrestamoTests(TestCase):
    def setUp(self):
        self.estudiante = Estudiante.objects.create(matricula="T1", nombre="Prueba Uno", carrera="X")
        self.libro = Libro.objects.create(isbn="L1", titulo="Libro 1", autor="A", ejemplares_totales=2, ejemplares_disponibles=2)
        self.limite = date.today() + timedelta(days=7)

    def test_prestamo_descuenta_ejemplar(self):
        registrar_prestamo(self.estudiante, self.libro, self.limite)
        self.libro.refresh_from_db()
        self.assertEqual(self.libro.ejemplares_disponibles, 1)

    def test_sin_ejemplares_se_rechaza(self):
        Libro.objects.filter(pk=self.libro.pk).update(ejemplares_disponibles=0)
        with self.assertRaises(ValidationError):
            registrar_prestamo(self.estudiante, self.libro, self.limite)

    def test_no_repite_mismo_libro(self):
        registrar_prestamo(self.estudiante, self.libro, self.limite)
        with self.assertRaises(ValidationError):
            registrar_prestamo(self.estudiante, self.libro, self.limite)

    def test_limite_de_tres_prestamos(self):
        for i in range(3):
            libro = Libro.objects.create(isbn=f"X{i}", titulo=f"X{i}", autor="A", ejemplares_totales=1, ejemplares_disponibles=1)
            registrar_prestamo(self.estudiante, libro, self.limite)
        with self.assertRaises(ValidationError):
            registrar_prestamo(self.estudiante, self.libro, self.limite)

    def test_vencido_bloquea_nuevos_prestamos(self):
        Prestamo.objects.create(
            estudiante=self.estudiante, libro=self.libro,
            fecha_prestamo=date.today() - timedelta(days=10),
            fecha_limite=date.today() - timedelta(days=3),
            estado=Prestamo.Estado.ACTIVO,
        )
        otro = Libro.objects.create(isbn="L2", titulo="Libro 2", autor="A", ejemplares_totales=1, ejemplares_disponibles=1)
        with self.assertRaises(ValidationError):
            registrar_prestamo(self.estudiante, otro, self.limite)
        self.assertEqual(Prestamo.objects.get().estado, Prestamo.Estado.VENCIDO)

    def test_fecha_limite_pasada_se_rechaza(self):
        with self.assertRaises(ValidationError):
            registrar_prestamo(self.estudiante, self.libro, date.today() - timedelta(days=1))

    def test_devolucion_repone_ejemplar_y_no_se_repite(self):
        p = registrar_prestamo(self.estudiante, self.libro, self.limite)
        registrar_devolucion(p.pk, BUENO)
        self.libro.refresh_from_db()
        p.refresh_from_db()
        self.assertEqual(self.libro.ejemplares_disponibles, 2)
        self.assertEqual(p.estado, Prestamo.Estado.DEVUELTO)
        self.assertEqual(p.fecha_devolucion, date.today())
        with self.assertRaises(ValidationError):
            registrar_devolucion(p.pk, BUENO)

    def test_devolucion_tardia_calcula_retraso(self):
        p = Prestamo.objects.create(
            estudiante=self.estudiante, libro=self.libro,
            fecha_prestamo=date.today() - timedelta(days=10),
            fecha_limite=date.today() - timedelta(days=3),
            estado=Prestamo.Estado.VENCIDO,
        )
        Libro.objects.filter(pk=self.libro.pk).update(ejemplares_disponibles=1)
        p = registrar_devolucion(p.pk, BUENO)
        self.assertEqual(p.dias_retraso, 3)

    def test_plazo_maximo_se_respeta(self):
        demasiado = date.today() + timedelta(days=Prestamo.DIAS_MAXIMOS + 1)
        with self.assertRaises(ValidationError):
            registrar_prestamo(self.estudiante, self.libro, demasiado)
        limite_ok = date.today() + timedelta(days=Prestamo.DIAS_MAXIMOS)
        self.assertEqual(registrar_prestamo(self.estudiante, self.libro, limite_ok).fecha_limite, limite_ok)

    def test_devolucion_en_buen_estado(self):
        p = registrar_prestamo(self.estudiante, self.libro, self.limite)
        p = registrar_devolucion(p.pk, BUENO)
        self.assertEqual(p.estado_devolucion, BUENO)
        self.assertFalse(p.devuelto_en_mal_estado)

    def test_devolucion_en_mal_estado_exige_observacion(self):
        p = registrar_prestamo(self.estudiante, self.libro, self.limite)
        with self.assertRaises(ValidationError):
            registrar_devolucion(p.pk, MALO, "   ")
        p.refresh_from_db()
        self.assertEqual(p.estado, Prestamo.Estado.ACTIVO)  # no se registró nada
        p = registrar_devolucion(p.pk, MALO, "Hojas sueltas")
        self.assertTrue(p.devuelto_en_mal_estado)
        self.assertEqual(p.observaciones_devolucion, "Hojas sueltas")

    def test_devolucion_exige_indicar_estado(self):
        p = registrar_prestamo(self.estudiante, self.libro, self.limite)
        for invalido in ("", None, "REGULAR"):
            with self.assertRaises(ValidationError):
                registrar_devolucion(p.pk, invalido)

    def test_alertas_por_vencer_y_vencidos(self):
        hoy = date.today()
        otro = Libro.objects.create(isbn="L3", titulo="Libro 3", autor="A", ejemplares_totales=1, ejemplares_disponibles=1)
        lejano = Libro.objects.create(isbn="L4", titulo="Libro 4", autor="A", ejemplares_totales=1, ejemplares_disponibles=1)
        cerca = Prestamo.objects.create(estudiante=self.estudiante, libro=self.libro, fecha_prestamo=hoy, fecha_limite=hoy + timedelta(days=1))
        hoy_vence = Prestamo.objects.create(estudiante=self.estudiante, libro=otro, fecha_prestamo=hoy, fecha_limite=hoy)
        lejos = Prestamo.objects.create(estudiante=self.estudiante, libro=lejano, fecha_prestamo=hoy, fecha_limite=hoy + timedelta(days=Prestamo.DIAS_AVISO + 1))
        self.assertTrue(cerca.por_vencer)
        self.assertEqual(cerca.aviso, "Vence mañana")
        self.assertEqual(hoy_vence.aviso, "Vence hoy")
        self.assertFalse(lejos.por_vencer)
        self.assertEqual(lejos.aviso, "")
        self.assertEqual(Prestamo.por_vencer_qs().count(), 2)
        self.assertEqual(Prestamo.vencidos_qs().count(), 0)
        Prestamo.objects.filter(pk=lejos.pk).update(fecha_limite=hoy - timedelta(days=2))
        self.assertEqual(Prestamo.vencidos_qs().count(), 1)
        lejos.refresh_from_db()
        self.assertEqual(lejos.aviso, "Vencido hace 2 día(s)")


class InterfazTests(TestCase):
    def setUp(self):
        get_user_model().objects.create_user("bibliotecario", password="clave-de-prueba-123")
        self.estudiante = Estudiante.objects.create(matricula="T1", nombre="Prueba Uno", carrera="X")
        self.libro = Libro.objects.create(isbn="L1", titulo="Libro 1", autor="A", ejemplares_totales=1, ejemplares_disponibles=1)

    def test_paginas_privadas_piden_login(self):
        for nombre in ("dashboard", "libro_lista", "estudiante_lista", "prestamo_lista", "prestamo_nuevo"):
            r = self.client.get(reverse(nombre))
            self.assertEqual(r.status_code, 302, nombre)
            self.assertIn("/cuenta/login/", r["Location"])

    def test_disponibilidad_es_publica(self):
        r = self.client.get(reverse("disponibilidad"))
        self.assertContains(r, "Libro 1")

    def test_todas_las_paginas_cargan_con_sesion(self):
        self.client.login(username="bibliotecario", password="clave-de-prueba-123")
        for nombre in ("dashboard", "libro_lista", "libro_nuevo", "estudiante_lista", "estudiante_nuevo", "prestamo_lista", "prestamo_nuevo", "disponibilidad"):
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 200, nombre)

    def test_flujo_completo_prestamo_y_devolucion(self):
        self.client.login(username="bibliotecario", password="clave-de-prueba-123")
        r = self.client.post(reverse("prestamo_nuevo"), {
            "matricula": self.estudiante.matricula,
            "libro": self.libro.pk,
            "fecha_limite": (date.today() + timedelta(days=7)).isoformat(),
        })
        self.assertRedirects(r, reverse("prestamo_lista"))
        self.libro.refresh_from_db()
        self.assertEqual(self.libro.ejemplares_disponibles, 0)
        r = self.client.get(reverse("libro_lista"))
        self.assertNotContains(r, "Prestar</a>")
        prestamo = Prestamo.objects.get()
        self.client.post(reverse("prestamo_devolver", args=[prestamo.pk]), {"estado_devolucion": "BUENO"})
        self.libro.refresh_from_db()
        prestamo.refresh_from_db()
        self.assertEqual(self.libro.ejemplares_disponibles, 1)
        self.assertEqual(prestamo.estado_devolucion, "BUENO")

    def test_alta_de_libro_y_estudiante(self):
        self.client.login(username="bibliotecario", password="clave-de-prueba-123")
        self.client.post(reverse("libro_nuevo"), {"isbn": "N1", "titulo": "Nuevo", "autor": "Z", "ejemplares_totales": 3})
        self.assertEqual(Libro.objects.get(isbn="N1").ejemplares_disponibles, 3)
        self.client.post(reverse("estudiante_nuevo"), {"matricula": "M9", "nombre": "Nuevo Est", "carrera": "C", "correo": ""})
        self.assertTrue(Estudiante.objects.filter(matricula="M9").exists())

    def test_no_elimina_libro_con_prestamos(self):
        self.client.login(username="bibliotecario", password="clave-de-prueba-123")
        registrar_prestamo(self.estudiante, self.libro, date.today() + timedelta(days=3))
        self.client.post(reverse("libro_eliminar", args=[self.libro.pk]))
        self.assertTrue(Libro.objects.filter(pk=self.libro.pk).exists())

    def test_no_reduce_total_por_debajo_de_prestados(self):
        self.client.login(username="bibliotecario", password="clave-de-prueba-123")
        libro = Libro.objects.create(isbn="L9", titulo="L9", autor="A", ejemplares_totales=2, ejemplares_disponibles=2)
        registrar_prestamo(self.estudiante, libro, date.today() + timedelta(days=3))
        r = self.client.post(reverse("libro_editar", args=[libro.pk]), {"isbn": "L9", "titulo": "L9", "autor": "A", "ejemplares_totales": 0})
        self.assertEqual(r.status_code, 200)
        r = self.client.post(reverse("libro_editar", args=[libro.pk]), {"isbn": "L9", "titulo": "L9", "autor": "A", "ejemplares_totales": 3})
        libro.refresh_from_db()
        self.assertEqual((libro.ejemplares_totales, libro.ejemplares_disponibles), (3, 2))


class MejorasInterfazTests(TestCase):
    def setUp(self):
        get_user_model().objects.create_user("bibliotecario", password="clave-de-prueba-123")
        self.client.login(username="bibliotecario", password="clave-de-prueba-123")
        self.estudiante = Estudiante.objects.create(matricula="ab123", nombre="Prueba Uno", carrera="X")
        Estudiante.objects.create(matricula="AB124", nombre="Prueba Dos", carrera="X")
        self.libro = Libro.objects.create(isbn="L1", titulo="Libro 1", autor="A", ejemplares_totales=2, ejemplares_disponibles=2)

    def _datos(self, **extra):
        datos = {
            "matricula": self.estudiante.matricula,
            "libro": self.libro.pk,
            "fecha_limite": (date.today() + timedelta(days=5)).isoformat(),
        }
        datos.update(extra)
        return datos

    # --- búsqueda por matrícula ---
    def test_busqueda_exacta_por_matricula_abre_la_ficha(self):
        r = self.client.get(reverse("estudiante_lista"), {"matricula": "AB123"})  # sin importar mayúsculas
        self.assertRedirects(r, reverse("estudiante_detalle", args=[self.estudiante.pk]))

    def test_busqueda_de_matricula_inexistente_avisa(self):
        r = self.client.get(reverse("estudiante_lista"), {"matricula": "ZZ999"})
        self.assertContains(r, "No existe ningún estudiante con la matrícula")

    def test_busqueda_parcial_de_matricula(self):
        r = self.client.get(reverse("estudiante_lista"), {"matricula": "AB12"})
        self.assertContains(r, "Prueba Uno")
        self.assertContains(r, "Prueba Dos")

    def test_consulta_rapida_json_por_matricula(self):
        r = self.client.get(reverse("estudiante_buscar"), {"matricula": "AB123"}).json()
        self.assertTrue(r["encontrado"])
        self.assertTrue(r["puede"])
        self.assertEqual(r["nombre"], "Prueba Uno")
        r = self.client.get(reverse("estudiante_buscar"), {"matricula": "NOEXISTE"}).json()
        self.assertFalse(r["encontrado"])

    def test_consulta_rapida_indica_que_no_puede_pedir_si_tiene_vencido(self):
        Prestamo.objects.create(
            estudiante=self.estudiante, libro=self.libro,
            fecha_prestamo=date.today() - timedelta(days=9), fecha_limite=date.today() - timedelta(days=2),
        )
        r = self.client.get(reverse("estudiante_buscar"), {"matricula": "ab123"}).json()
        self.assertFalse(r["puede"])
        self.assertEqual(r["vencidos"], 1)

    def test_ficha_del_estudiante_carga(self):
        r = self.client.get(reverse("estudiante_detalle", args=[self.estudiante.pk]))
        self.assertContains(r, "Prueba Uno")

    def test_prestamo_por_matricula_en_el_formulario(self):
        r = self.client.post(reverse("prestamo_nuevo"), self._datos(matricula="AB123"))
        self.assertRedirects(r, reverse("prestamo_lista"))
        self.assertEqual(Prestamo.objects.get().estudiante, self.estudiante)

    def test_matricula_inexistente_en_prestamo_muestra_error(self):
        r = self.client.post(reverse("prestamo_nuevo"), self._datos(matricula="NOEXISTE"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "No existe ningún estudiante con la matrícula")
        self.assertEqual(Prestamo.objects.count(), 0)

    # --- plazo fijado por el bibliotecario ---
    def test_el_bibliotecario_fija_la_fecha_limite(self):
        limite = date.today() + timedelta(days=12)
        self.client.post(reverse("prestamo_nuevo"), self._datos(fecha_limite=limite.isoformat()))
        self.assertEqual(Prestamo.objects.get().fecha_limite, limite)

    def test_plazo_mayor_al_maximo_se_rechaza_en_el_formulario(self):
        demasiado = date.today() + timedelta(days=Prestamo.DIAS_MAXIMOS + 5)
        r = self.client.post(reverse("prestamo_nuevo"), self._datos(fecha_limite=demasiado.isoformat()))
        self.assertContains(r, "plazo máximo")
        self.assertEqual(Prestamo.objects.count(), 0)

    def test_fecha_en_el_pasado_se_rechaza_en_el_formulario(self):
        ayer = date.today() - timedelta(days=1)
        r = self.client.post(reverse("prestamo_nuevo"), self._datos(fecha_limite=ayer.isoformat()))
        self.assertContains(r, "anterior a hoy")

    # --- alertas ---
    def test_banner_de_alertas_en_las_pantallas(self):
        hoy = date.today()
        otro = Libro.objects.create(isbn="L2", titulo="Libro 2", autor="A", ejemplares_totales=1, ejemplares_disponibles=1)
        Prestamo.objects.create(estudiante=self.estudiante, libro=self.libro, fecha_prestamo=hoy - timedelta(days=9), fecha_limite=hoy - timedelta(days=2))
        Prestamo.objects.create(estudiante=Estudiante.objects.get(matricula="AB124"), libro=otro, fecha_prestamo=hoy, fecha_limite=hoy + timedelta(days=1))
        for nombre in ("dashboard", "prestamo_lista", "estudiante_lista", "libro_lista"):
            r = self.client.get(reverse(nombre))
            self.assertContains(r, "1 préstamo vencido", msg_prefix=nombre)
            self.assertContains(r, "1 préstamo por vencer", msg_prefix=nombre)

    def test_sin_alertas_no_hay_banner(self):
        r = self.client.get(reverse("dashboard"))
        self.assertNotContains(r, "aviso-rojo")
        self.assertNotContains(r, "aviso-ambar")

    def test_filtro_por_vencer_en_lista(self):
        hoy = date.today()
        Prestamo.objects.create(estudiante=self.estudiante, libro=self.libro, fecha_prestamo=hoy, fecha_limite=hoy + timedelta(days=1))
        r = self.client.get(reverse("prestamo_lista"), {"estado": "POR_VENCER"})
        self.assertContains(r, "Vence mañana")

    def test_el_banner_no_aparece_sin_sesion(self):
        self.client.logout()
        r = self.client.get(reverse("disponibilidad"))
        self.assertNotContains(r, "aviso-rojo")

    # --- estado en que se recibe el libro ---
    def test_pantalla_de_devolucion_pide_el_estado(self):
        p = Prestamo.objects.create(estudiante=self.estudiante, libro=self.libro, fecha_prestamo=date.today(), fecha_limite=date.today() + timedelta(days=3))
        r = self.client.get(reverse("prestamo_devolver", args=[p.pk]))
        self.assertContains(r, "Buen estado")
        self.assertContains(r, "Mal estado")

    def test_no_se_devuelve_sin_elegir_estado(self):
        p = Prestamo.objects.create(estudiante=self.estudiante, libro=self.libro, fecha_prestamo=date.today(), fecha_limite=date.today() + timedelta(days=3))
        r = self.client.post(reverse("prestamo_devolver", args=[p.pk]), {})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Indica en qué estado se recibió el libro")
        p.refresh_from_db()
        self.assertEqual(p.estado, Prestamo.Estado.ACTIVO)

    def test_mal_estado_sin_observacion_se_rechaza(self):
        p = Prestamo.objects.create(estudiante=self.estudiante, libro=self.libro, fecha_prestamo=date.today(), fecha_limite=date.today() + timedelta(days=3))
        r = self.client.post(reverse("prestamo_devolver", args=[p.pk]), {"estado_devolucion": "MALO", "observaciones": ""})
        self.assertContains(r, "Describe brevemente el daño")
        p.refresh_from_db()
        self.assertEqual(p.estado, Prestamo.Estado.ACTIVO)

    def test_devolucion_en_mal_estado_queda_registrada_y_visible(self):
        p = Prestamo.objects.create(estudiante=self.estudiante, libro=self.libro, fecha_prestamo=date.today(), fecha_limite=date.today() + timedelta(days=3))
        Libro.objects.filter(pk=self.libro.pk).update(ejemplares_disponibles=1)
        r = self.client.post(
            reverse("prestamo_devolver", args=[p.pk]),
            {"estado_devolucion": "MALO", "observaciones": "Portada rota"},
            follow=True,
        )
        self.assertContains(r, "MAL ESTADO")
        p.refresh_from_db()
        self.assertEqual((p.estado, p.estado_devolucion, p.observaciones_devolucion), ("DEVUELTO", "MALO", "Portada rota"))
        self.assertContains(self.client.get(reverse("prestamo_lista")), "Mal estado")
        self.assertContains(self.client.get(reverse("dashboard")), "Portada rota")
        self.assertContains(self.client.get(reverse("prestamo_lista"), {"estado": "MAL_ESTADO"}), "Portada rota")

    def test_ya_devuelto_no_se_vuelve_a_devolver(self):
        p = Prestamo.objects.create(
            estudiante=self.estudiante, libro=self.libro, fecha_prestamo=date.today(), fecha_limite=date.today(),
            fecha_devolucion=date.today(), estado=Prestamo.Estado.DEVUELTO, estado_devolucion=BUENO,
        )
        r = self.client.get(reverse("prestamo_devolver", args=[p.pk]))
        self.assertRedirects(r, reverse("prestamo_lista"))

    def test_next_externo_se_ignora(self):
        p = Prestamo.objects.create(estudiante=self.estudiante, libro=self.libro, fecha_prestamo=date.today(), fecha_limite=date.today() + timedelta(days=3))
        Libro.objects.filter(pk=self.libro.pk).update(ejemplares_disponibles=1)
        r = self.client.post(reverse("prestamo_devolver", args=[p.pk]), {"estado_devolucion": "BUENO", "next": "https://malo.example/"})
        self.assertRedirects(r, reverse("prestamo_lista"))
