# Sistema de Gestión de Préstamos y Devoluciones — Biblioteca "Conocimiento"

Proyecto de Ingeniería de Software. Equipo 20, grupo XA.
Integrantes: Avianeda Rueda Daniel y Robles Torres Azalia.

## Propósito
Aplicación web para que el personal de la biblioteca registre préstamos y devoluciones, controle los ejemplares disponibles y detecte los préstamos vencidos. Los estudiantes pueden consultar la disponibilidad de los libros sin iniciar sesión.

## Stack
Python 3.12 o superior, Django 6.1.3, MySQL/MariaDB, mysqlclient 2.3.0, python-dotenv 1.2.4, HTML y CSS propios, Visual Studio Code, Git y GitHub.

## Casos de uso implementados
| Caso | Descripción | Dónde |
|---|---|---|
| CU01 | Gestionar catálogo de libros | `/libros/` |
| CU02 | Gestionar estudiantes y buscarlos por matrícula | `/estudiantes/` (campo «Matrícula») y ficha en `/estudiantes/<id>/` |
| CU03 | Registrar préstamo (por matrícula, con plazo fijado por el bibliotecario) | `/prestamos/nuevo/` |
| CU04 | Registrar devolución indicando el estado del libro (buen o mal estado) | `/prestamos/` (botón «Registrar devolución») |
| CU05 | Consultar disponibilidad de libros | `/libros/disponibilidad/` (pública) |
| CU06 | Consultar estado de préstamos, vencimientos y alertas | aviso en todas las pantallas, `/` (panel) y `/prestamos/` |

Reglas de negocio (`prestamos/servicios.py`):
- No se presta un libro sin ejemplares disponibles.
- Máximo 3 préstamos abiertos por estudiante.
- Un estudiante con préstamos vencidos no puede solicitar otro.
- No se repite el mismo libro para el mismo estudiante.
- Cada préstamo descuenta un ejemplar y cada devolución lo repone.
- Un préstamo activo cuya fecha límite ya pasó se marca como vencido.
- El bibliotecario fija la fecha límite de cada préstamo (accesos rápidos de 3, 7, 15 y 30 días). No puede ser anterior a hoy ni mayor a 60 días (`Prestamo.DIAS_MAXIMOS`).
- Alertas: aviso rojo para préstamos vencidos y aviso ámbar para los que vencen en los próximos 2 días (`Prestamo.DIAS_AVISO`), visibles en todas las pantallas del personal, en el panel y en la lista de préstamos (filtro «Por vencer»).
- Al devolver, el bibliotecario debe indicar si el libro se recibió en buen o mal estado; en mal estado la observación es obligatoria. Queda guardado en el préstamo y se puede filtrar con «Devueltos en mal estado».
- Búsqueda de alumnos por matrícula: en `/estudiantes/` (matrícula exacta abre su ficha) y en el formulario de préstamo, que confirma el nombre y si puede pedir libros.
- No se eliminan libros ni estudiantes con préstamos registrados.

## Instalación y ejecución (Windows, PowerShell)

1. Entrar a la carpeta del proyecto y crear el entorno virtual:
   ```
   python -m venv venv
   venv\Scripts\Activate.ps1
   ```
2. Instalar dependencias:
   ```
   pip install -r requirements.txt
   ```
3. Encender MySQL (en XAMPP, botón Start junto a MySQL) y crear la base de datos. Abrir phpMyAdmin, pestaña SQL, pegar el contenido de `database/schema.sql` y ejecutar. El script crea la base `biblioteca_conocimiento`, las tablas con sus llaves primarias y foráneas y datos ficticios.
4. Copiar `.env.example` a `.env` y escribir los valores propios (el archivo `.env` no se sube a GitHub):
   ```
   copy .env.example .env
   ```
   Con XAMPP el usuario es `root` y la contraseña va vacía.
5. Registrar las migraciones de Django sobre las tablas ya creadas por el script y crear las tablas internas del framework (usuarios y sesiones):
   ```
   python manage.py migrate --fake-initial
   ```
   Si la base no se creó con el script, basta con crear una base vacía `biblioteca_conocimiento` y ejecutar `python manage.py migrate`.
6. Crear el usuario del personal:
   ```
   python manage.py createsuperuser
   ```
7. Cargar los datos ficticios de demostración (opcional; si se repite, restablece los préstamos de demostración para que las alertas sigan visibles):
   ```
   python manage.py cargar_datos_demo
   ```
8. Ejecutar:
   ```
   python manage.py runserver
   ```
9. Abrir `http://127.0.0.1:8000/`, iniciar sesión con el usuario creado y probar los casos de uso.

Si ya tenías el proyecto funcionando y solo actualizas el código, basta con aplicar la nueva migración (agrega a la tabla de préstamos las columnas `estado_devolucion` y `observaciones_devolucion`):
```
python manage.py migrate
```

Demostración técnica de la conexión: `http://127.0.0.1:8000/estado-bd/` muestra los totales de libros, estudiantes y préstamos leídos desde MySQL.

## Versiones de MariaDB y MySQL
Django 6.1 requiere MariaDB 10.11 o superior, o MySQL 8.4 o superior. Para comprobar la versión, ejecutar en phpMyAdmin `SELECT VERSION();`. Si es una versión anterior (por ejemplo MariaDB 10.5 a 10.10, o MySQL 8.0), instalar las dependencias con:
```
pip install -r requirements-mariadb-antiguo.txt
```
Eso usa Django 5.2 LTS, que funciona con MariaDB 10.5 o superior y MySQL 8.0 o superior. El código del proyecto es el mismo.

## Problemas con mysqlclient
Si `pip install` no puede instalar `mysqlclient`, instalar el controlador alternativo y volver a ejecutar:
```
pip install PyMySQL cryptography
```
El proyecto lo detecta automáticamente (`config/__init__.py`).

## Probar sin MySQL
Para una prueba rápida con SQLite, definir `DB_ENGINE=sqlite` en `.env`. La entrega de la actividad debe demostrarse con MySQL.

## Pruebas automáticas
```
python manage.py test
```
Verifican las reglas de préstamo, devolución, vencimientos y las pantallas principales.

## Estructura
- `config/`: configuración del proyecto
- `catalogo/`: modelo Libro, formularios y vistas del catálogo y la disponibilidad
- `prestamos/`: modelos Estudiante y Prestamo, reglas de negocio, vistas y comando de datos ficticios
- `templates/` y `static/`: interfaz
- `database/schema.sql`: script de creación de la base de datos
- `docs/`: alcance y trazabilidad

## Datos
Todos los registros de demostración son ficticios. No se incluyen datos personales reales ni credenciales.
