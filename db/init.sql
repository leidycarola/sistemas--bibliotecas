CREATE TABLE IF NOT EXISTS libros (
  id INT AUTO_INCREMENT PRIMARY KEY,
  titulo VARCHAR(150) NOT NULL,
  autor VARCHAR(120) NOT NULL,
  disponible BOOLEAN NOT NULL DEFAULT TRUE
);

INSERT INTO libros (titulo, autor, disponible) VALUES
  ('Cien años de soledad', 'Gabriel García Márquez', TRUE),
  ('El amor en los tiempos del cólera', 'Gabriel García Márquez', TRUE),
  ('Don Quijote de la Mancha', 'Miguel de Cervantes', FALSE);
