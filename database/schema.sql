CREATE DATABASE IF NOT EXISTS biblioteca_conocimiento
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE biblioteca_conocimiento;

CREATE TABLE catalogo_libro (
  id BIGINT NOT NULL AUTO_INCREMENT,
  isbn VARCHAR(20) NOT NULL,
  titulo VARCHAR(200) NOT NULL,
  autor VARCHAR(150) NOT NULL,
  ejemplares_totales INT UNSIGNED NOT NULL DEFAULT 1,
  ejemplares_disponibles INT UNSIGNED NOT NULL DEFAULT 1,
  PRIMARY KEY (id),
  UNIQUE KEY uq_libro_isbn (isbn)
) ENGINE=InnoDB;

CREATE TABLE prestamos_estudiante (
  id BIGINT NOT NULL AUTO_INCREMENT,
  matricula VARCHAR(15) NOT NULL,
  nombre VARCHAR(150) NOT NULL,
  carrera VARCHAR(100) NOT NULL,
  correo VARCHAR(254) NOT NULL DEFAULT '',
  PRIMARY KEY (id),
  UNIQUE KEY uq_estudiante_matricula (matricula)
) ENGINE=InnoDB;

CREATE TABLE prestamos_prestamo (
  id BIGINT NOT NULL AUTO_INCREMENT,
  estudiante_id BIGINT NOT NULL,
  libro_id BIGINT NOT NULL,
  fecha_prestamo DATE NOT NULL,
  fecha_limite DATE NOT NULL,
  fecha_devolucion DATE NULL,
  estado VARCHAR(10) NOT NULL DEFAULT 'ACTIVO',
  estado_devolucion VARCHAR(10) NOT NULL DEFAULT '',
  observaciones_devolucion VARCHAR(255) NOT NULL DEFAULT '',
  PRIMARY KEY (id),
  CONSTRAINT fk_prestamo_estudiante FOREIGN KEY (estudiante_id)
    REFERENCES prestamos_estudiante (id) ON DELETE RESTRICT,
  CONSTRAINT fk_prestamo_libro FOREIGN KEY (libro_id)
    REFERENCES catalogo_libro (id) ON DELETE RESTRICT
) ENGINE=InnoDB;

INSERT INTO catalogo_libro (isbn, titulo, autor, ejemplares_totales, ejemplares_disponibles) VALUES
  ('000-DEMO-0001', 'Libro de demostración 1', 'Autor Ficticio', 3, 2),
  ('000-DEMO-0002', 'Libro de demostración 2', 'Autora Ficticia', 1, 1);

INSERT INTO prestamos_estudiante (matricula, nombre, carrera, correo) VALUES
  ('DEMO0001', 'Estudiante Ficticio Uno', 'Carrera de demostración', 'demo1@example.com'),
  ('DEMO0002', 'Estudiante Ficticio Dos', 'Carrera de demostración', 'demo2@example.com');

INSERT INTO prestamos_prestamo (estudiante_id, libro_id, fecha_prestamo, fecha_limite, estado)
VALUES (1, 1, CURDATE(), DATE_ADD(CURDATE(), INTERVAL 7 DAY), 'ACTIVO');
