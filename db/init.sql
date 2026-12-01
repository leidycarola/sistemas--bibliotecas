CREATE TABLE IF NOT EXISTS libros (
  id INT AUTO_INCREMENT PRIMARY KEY,
  titulo VARCHAR(200) NOT NULL,
  autor VARCHAR(150) NOT NULL,
  anio INT DEFAULT NULL,
  categoria VARCHAR(100) DEFAULT 'General',
  disponible TINYINT(1) NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS prestamos (
  id INT AUTO_INCREMENT PRIMARY KEY,
  libro_id INT NOT NULL,
  lector VARCHAR(150) NOT NULL,
  fecha_prestamo TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  fecha_devolucion TIMESTAMP NULL DEFAULT NULL,
  FOREIGN KEY (libro_id) REFERENCES libros(id) ON DELETE CASCADE
);

INSERT INTO libros (titulo, autor, anio, categoria, disponible)
SELECT 'Cien años de soledad', 'Gabriel García Márquez', 1967, 'Realismo mágico', 1
WHERE NOT EXISTS (SELECT 1 FROM libros);

INSERT INTO libros (titulo, autor, anio, categoria, disponible)
SELECT 'El amor en los tiempos del cólera', 'Gabriel García Márquez', 1985, 'Novela', 1
WHERE (SELECT COUNT(*) FROM libros) = 1;

INSERT INTO libros (titulo, autor, anio, categoria, disponible)
SELECT 'Don Quijote de la Mancha', 'Miguel de Cervantes', 1605, 'Clásico', 0
WHERE (SELECT COUNT(*) FROM libros) = 2;
