import json
import os
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
import pymysql

DB_HOST = os.getenv("DB_HOST", "db")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_NAME = os.getenv("DB_NAME", "db_biblioteca")
DB_USER = os.getenv("DB_USER", "admin_biblio")
DB_PASSWORD = os.getenv("DB_PASSWORD", "ClaveSeguraBiblioteca2026!")


def get_connection():
    for _ in range(15):
        try:
            return pymysql.connect(
                host=DB_HOST,
                port=DB_PORT,
                user=DB_USER,
                password=DB_PASSWORD,
                database=DB_NAME,
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=True,
            )
        except Exception:
            time.sleep(2)
    raise RuntimeError("No se pudo conectar a MariaDB")


class BibliotecaHandler(BaseHTTPRequestHandler):
    def _send_json(self, status_code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/libros", "/api/libros"):
            try:
                conn = get_connection()
                with conn.cursor() as cursor:
                    cursor.execute("SELECT id, titulo, autor, disponible FROM libros")
                    libros = cursor.fetchall()
                conn.close()
                self._send_json(200, {"total": len(libros), "libros": libros})
            except Exception as exc:
                self._send_json(500, {"error": str(exc)})
        else:
            self._send_json(200, {"estado": "API de Biblioteca operativa"})

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", 8000), BibliotecaHandler)
    server.serve_forever()
