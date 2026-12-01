# Sistema de Gestión Bibliotecaria (Arquitectura de 3 Capas con Docker)

Despliegue contenerizado sobre Ubuntu (`192.168.6.238`) orquestado con Docker Compose sobre la red interna `red_biblioteca` y persistencia en MariaDB (`sistema-biblioteca_datos_mariadb`).

## Estructura del Proyecto

* **`frontend/` (Capa de Presentación y Proxy Web):**
  * `frontend/html/index.html`: Interfaz web (catálogo, búsqueda, filtros, alta/edición de libros y préstamos/devoluciones).
  * `frontend/nginx.conf`: Configuración de Nginx (`8080:80`) y proxy inverso (`/api/` -> `api:8000`).
* **`api/` (Capa de Negocio / API REST):**
  * `api/app.py`: Servicio REST en Python (`GET`, `POST`, `PUT`, `PATCH`, `DELETE` para libros y préstamos).
  * `api/Dockerfile` y `api/requirements.txt`: Construcción de la imagen de la API.
* **`db/` (Capa de Base de Datos):**
  * `db/init.sql`: Definición de tablas (`libros`, `prestamos`) y datos semilla para MariaDB.
* **`docker-compose.yml`:** Orquestación de los tres servicios (`biblioteca_web`, `biblioteca_api`, `biblioteca_db`), red privada y volumen persistente.
