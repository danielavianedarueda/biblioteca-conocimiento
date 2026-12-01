# Alcance y trazabilidad

| Caso de uso | Prioridad | Responsable | Implementación |
|---|---|---|---|
| CU01 Gestionar catálogo de libros | Alta | Daniel | catalogo/views.py (libro_*), templates/catalogo/ |
| CU02 Gestionar estudiantes y buscar por matrícula | Alta | Azalia | prestamos/views.py (estudiante_lista, estudiante_detalle, estudiante_buscar), templates/prestamos/ |
| CU03 Registrar préstamo (plazo fijado por el bibliotecario) | Alta | Daniel con Azalia | prestamos/servicios.py (registrar_prestamo, validar_plazo), prestamo_nuevo |
| CU04 Registrar devolución y estado del libro (bueno o malo) | Alta | Azalia con Daniel | prestamos/servicios.py (registrar_devolucion), prestamo_devolver, DevolucionForm |
| CU05 Consultar disponibilidad de libros | Media | Daniel | catalogo/views.py (disponibilidad) |
| CU06 Consultar estado de préstamos, vencimientos y alertas | Media | Azalia | prestamos/views.py (dashboard, prestamo_lista), prestamos/context_processors.py, Prestamo.por_vencer_qs / vencidos_qs |

Pruebas automáticas: prestamos/tests.py.
