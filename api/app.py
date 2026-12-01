import json
import os
import re
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
import pymysql

DB_HOST = os.getenv("DB_HOST", "db")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_NAME = os.getenv("DB_NAME", "db_biblioteca")
DB_USER = os.getenv("DB_USER", "admin_biblio")
DB_PASSWORD = os.getenv("DB_PASSWORD", "ClaveSeguraBiblioteca2026!")

_schema_ready = False


def ensure_schema(conn):
    global _schema_ready
    if _schema_ready:
        return
    with conn.cursor() as cursor:
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS libros (
              id INT AUTO_INCREMENT PRIMARY KEY,
              titulo VARCHAR(200) NOT NULL,
              autor VARCHAR(150) NOT NULL,
              anio INT DEFAULT NULL,
              categoria VARCHAR(100) DEFAULT 'General',
              disponible TINYINT(1) NOT NULL DEFAULT 1
            )
            """
        )
        cursor.execute("SHOW COLUMNS FROM libros LIKE 'anio'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE libros ADD COLUMN anio INT DEFAULT NULL")

        cursor.execute("SHOW COLUMNS FROM libros LIKE 'categoria'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE libros ADD COLUMN categoria VARCHAR(100) DEFAULT 'General'")

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS prestamos (
              id INT AUTO_INCREMENT PRIMARY KEY,
              libro_id INT NOT NULL,
              lector VARCHAR(150) NOT NULL,
              fecha_prestamo TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
              fecha_devolucion TIMESTAMP NULL DEFAULT NULL,
              FOREIGN KEY (libro_id) REFERENCES libros(id) ON DELETE CASCADE
            )
            """
        )
    _schema_ready = True


def get_connection():
    for _ in range(15):
        try:
            conn = pymysql.connect(
                host=DB_HOST,
                port=DB_PORT,
                user=DB_USER,
                password=DB_PASSWORD,
                database=DB_NAME,
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=True,
            )
            ensure_schema(conn)
            return conn
        except Exception:
            time.sleep(2)
    raise RuntimeError("No se pudo conectar a MariaDB")


def parse_libro_id(path):
    clean = path.split("?", 1)[0].rstrip("/")
    for prefix in ("/api/libros/", "/libros/"):
        if clean.startswith(prefix):
            raw_id = clean[len(prefix):]
            if raw_id.isdigit():
                return int(raw_id)
    return None


def parse_devolver_id(path):
    clean = path.split("?", 1)[0].rstrip("/")
    m = re.match(r"^/(?:api/)?prestamos/(\d+)/devolver$", clean)
    return int(m.group(1)) if m else None


class BibliotecaHandler(BaseHTTPRequestHandler):
    def _send_json(self, status_code, payload):
        body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(length).decode("utf-8") if length > 0 else ""
        return json.loads(raw_body) if raw_body else {}

    def do_GET(self):
        clean_path = self.path.split("?", 1)[0]
        if clean_path in ("/libros", "/api/libros"):
            try:
                conn = get_connection()
                with conn.cursor() as cursor:
                    cursor.execute(
                        "SELECT id, titulo, autor, anio, categoria, disponible FROM libros ORDER BY id ASC"
                    )
                    libros = cursor.fetchall()
                conn.close()
                self._send_json(200, {"total": len(libros), "libros": libros})
            except Exception as exc:
                self._send_json(500, {"error": str(exc)})
        elif clean_path in ("/prestamos", "/api/prestamos"):
            try:
                conn = get_connection()
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT p.id, p.libro_id, l.titulo, l.autor, p.lector,
                               p.fecha_prestamo, p.fecha_devolucion
                        FROM prestamos p
                        JOIN libros l ON l.id = p.libro_id
                        ORDER BY p.id DESC
                        """
                    )
                    prestamos = cursor.fetchall()
                conn.close()
                self._send_json(200, {"total": len(prestamos), "prestamos": prestamos})
            except Exception as exc:
                self._send_json(500, {"error": str(exc)})
        else:
            self._send_json(200, {"estado": "API de Biblioteca operativa"})

    def do_POST(self):
        clean_path = self.path.split("?", 1)[0]
        if clean_path in ("/libros", "/api/libros"):
            try:
                data = self._read_json()
                titulo = str(data.get("titulo", "")).strip()
                autor = str(data.get("autor", "")).strip()
                categoria = str(data.get("categoria", "General")).strip() or "General"
                anio_raw = data.get("anio")
                anio = int(anio_raw) if anio_raw not in (None, "") else None
                disponible = 1 if bool(data.get("disponible", True)) else 0

                if not titulo or not autor:
                    self._send_json(400, {"error": "Los campos 'titulo' y 'autor' son obligatorios"})
                    return

                conn = get_connection()
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO libros (titulo, autor, anio, categoria, disponible)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (titulo, autor, anio, categoria, disponible),
                    )
                    nuevo_id = cursor.lastrowid
                    cursor.execute(
                        "SELECT id, titulo, autor, anio, categoria, disponible FROM libros WHERE id = %s",
                        (nuevo_id,),
                    )
                    libro = cursor.fetchone()
                conn.close()
                self._send_json(201, {"mensaje": "Libro registrado", "libro": libro})
            except json.JSONDecodeError:
                self._send_json(400, {"error": "JSON inválido"})
            except ValueError:
                self._send_json(400, {"error": "El campo 'anio' debe ser numérico"})
            except Exception as exc:
                self._send_json(500, {"error": str(exc)})
        elif clean_path in ("/prestamos", "/api/prestamos"):
            try:
                data = self._read_json()
                libro_id = int(data.get("libro_id", 0))
                lector = str(data.get("lector", "")).strip()
                if not libro_id or not lector:
                    self._send_json(400, {"error": "Los campos 'libro_id' y 'lector' son obligatorios"})
                    return

                conn = get_connection()
                with conn.cursor() as cursor:
                    cursor.execute("SELECT id, titulo, disponible FROM libros WHERE id = %s", (libro_id,))
                    libro = cursor.fetchone()
                    if not libro:
                        conn.close()
                        self._send_json(404, {"error": "Libro no encontrado"})
                        return
                    if not libro["disponible"]:
                        conn.close()
                        self._send_json(400, {"error": "El libro ya se encuentra prestado"})
                        return

                    cursor.execute(
                        "INSERT INTO prestamos (libro_id, lector) VALUES (%s, %s)",
                        (libro_id, lector),
                    )
                    prestamo_id = cursor.lastrowid
                    cursor.execute("UPDATE libros SET disponible = 0 WHERE id = %s", (libro_id,))
                    cursor.execute(
                        """
                        SELECT p.id, p.libro_id, l.titulo, l.autor, p.lector,
                               p.fecha_prestamo, p.fecha_devolucion
                        FROM prestamos p
                        JOIN libros l ON l.id = p.libro_id
                        WHERE p.id = %s
                        """,
                        (prestamo_id,),
                    )
                    prestamo = cursor.fetchone()
                conn.close()
                self._send_json(201, {"mensaje": "Préstamo registrado", "prestamo": prestamo})
            except json.JSONDecodeError:
                self._send_json(400, {"error": "JSON inválido"})
            except Exception as exc:
                self._send_json(500, {"error": str(exc)})
        else:
            self._send_json(404, {"error": "Ruta no encontrada"})

    def do_PUT(self):
        libro_id = parse_libro_id(self.path)
        if libro_id is None:
            self._send_json(404, {"error": "Ruta o ID de libro no válido"})
            return

        try:
            data = self._read_json()
            conn = get_connection()
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT id, titulo, autor, anio, categoria, disponible FROM libros WHERE id = %s",
                    (libro_id,),
                )
                actual = cursor.fetchone()
                if not actual:
                    conn.close()
                    self._send_json(404, {"error": "Libro no encontrado"})
                    return

                titulo = str(data.get("titulo", actual["titulo"])).strip()
                autor = str(data.get("autor", actual["autor"])).strip()
                categoria = str(data.get("categoria", actual["categoria"] or "General")).strip()
                anio_raw = data.get("anio", actual["anio"])
                anio = int(anio_raw) if anio_raw not in (None, "") else None
                disponible = 1 if bool(data.get("disponible", actual["disponible"])) else 0

                if not titulo or not autor:
                    conn.close()
                    self._send_json(400, {"error": "Los campos 'titulo' y 'autor' son obligatorios"})
                    return

                cursor.execute(
                    """
                    UPDATE libros
                    SET titulo = %s, autor = %s, anio = %s, categoria = %s, disponible = %s
                    WHERE id = %s
                    """,
                    (titulo, autor, anio, categoria, disponible, libro_id),
                )
                cursor.execute(
                    "SELECT id, titulo, autor, anio, categoria, disponible FROM libros WHERE id = %s",
                    (libro_id,),
                )
                actualizado = cursor.fetchone()
            conn.close()
            self._send_json(200, {"mensaje": "Libro actualizado", "libro": actualizado})
        except json.JSONDecodeError:
            self._send_json(400, {"error": "JSON inválido"})
        except ValueError:
            self._send_json(400, {"error": "El campo 'anio' debe ser numérico"})
        except Exception as exc:
            self._send_json(500, {"error": str(exc)})

    def do_PATCH(self):
        devolver_id = parse_devolver_id(self.path)
        if devolver_id is not None:
            try:
                conn = get_connection()
                with conn.cursor() as cursor:
                    cursor.execute("SELECT id, libro_id, fecha_devolucion FROM prestamos WHERE id = %s", (devolver_id,))
                    prestamo = cursor.fetchone()
                    if not prestamo:
                        conn.close()
                        self._send_json(404, {"error": "Préstamo no encontrado"})
                        return
                    if prestamo["fecha_devolucion"] is None:
                        cursor.execute(
                            "UPDATE prestamos SET fecha_devolucion = CURRENT_TIMESTAMP WHERE id = %s",
                            (devolver_id,),
                        )
                    cursor.execute("UPDATE libros SET disponible = 1 WHERE id = %s", (prestamo["libro_id"],))
                    cursor.execute(
                        """
                        SELECT p.id, p.libro_id, l.titulo, l.autor, p.lector,
                               p.fecha_prestamo, p.fecha_devolucion
                        FROM prestamos p
                        JOIN libros l ON l.id = p.libro_id
                        WHERE p.id = %s
                        """,
                        (devolver_id,),
                    )
                    actualizado = cursor.fetchone()
                conn.close()
                self._send_json(200, {"mensaje": "Préstamo devuelto", "prestamo": actualizado})
            except Exception as exc:
                self._send_json(500, {"error": str(exc)})
            return

        libro_id = parse_libro_id(self.path)
        if libro_id is None:
            self._send_json(404, {"error": "Ruta o ID no válido"})
            return

        try:
            data = self._read_json()
            conn = get_connection()
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT id, titulo, autor, anio, categoria, disponible FROM libros WHERE id = %s",
                    (libro_id,),
                )
                actual = cursor.fetchone()
                if not actual:
                    conn.close()
                    self._send_json(404, {"error": "Libro no encontrado"})
                    return

                nuevo_estado = (
                    1 if bool(data["disponible"]) else 0
                    if "disponible" in data
                    else (0 if actual["disponible"] else 1)
                )
                cursor.execute("UPDATE libros SET disponible = %s WHERE id = %s", (nuevo_estado, libro_id))
                cursor.execute(
                    "SELECT id, titulo, autor, anio, categoria, disponible FROM libros WHERE id = %s",
                    (libro_id,),
                )
                actualizado = cursor.fetchone()
            conn.close()
            self._send_json(200, {"mensaje": "Estado actualizado", "libro": actualizado})
        except json.JSONDecodeError:
            self._send_json(400, {"error": "JSON inválido"})
        except Exception as exc:
            self._send_json(500, {"error": str(exc)})

    def do_DELETE(self):
        libro_id = parse_libro_id(self.path)
        if libro_id is None:
            self._send_json(404, {"error": "Ruta o ID de libro no válido"})
            return

        try:
            conn = get_connection()
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT id, titulo, autor, anio, categoria, disponible FROM libros WHERE id = %s",
                    (libro_id,),
                )
                libro = cursor.fetchone()
                if not libro:
                    conn.close()
                    self._send_json(404, {"error": "Libro no encontrado"})
                    return
                cursor.execute("DELETE FROM libros WHERE id = %s", (libro_id,))
            conn.close()
            self._send_json(200, {"mensaje": "Libro eliminado", "libro": libro})
        except Exception as exc:
            self._send_json(500, {"error": str(exc)})

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", 8000), BibliotecaHandler)
    server.serve_forever()
