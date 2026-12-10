# 🖥️ Servidor, datos y registros {: #server-and-logs }

## `PORT` {: #port }

Puerto del servidor web. Con Docker Compose, el puerto que se abre en el host: el contenedor siempre escucha en `6040`.

**Valor predeterminado**: `6040`.

## `TEST_PORT` {: #test-port }

Puerto del servidor de pruebas (`./dev.py server --test`).

**Valor predeterminado**: `6041`.

## `LIBREFOLIO_DATA_DIR` {: #librefolio-data-dir }

Carpeta de la base de datos, las subidas, los informes de brókeres y los registros; una ruta relativa parte de la carpeta del proyecto.

**Valor predeterminado**: `./backend/data/prod`.

**`LIBREFOLIO_DATA_DIR` con Docker**: fijada en `/app/backend/data/prod-docker`. Para mover los datos en el host, **en `docker-compose.yml`** cambia el lado izquierdo del volumen `./LibreFolio-data`.

## `LOG_LEVEL` {: #log-level }

Cuánto escribe el servidor en los registros: `TRACE`, `DEBUG`, `INFO`, `WARNING`, `ERROR` o `CRITICAL`.

**Valor predeterminado**: `INFO`.

En `DEBUG` o `TRACE`, la aplicación web también escribe en la consola del navegador cada llamada fallida al servidor, incluidas las rechazadas (una respuesta `4xx`); en los demás niveles, solo los errores del servidor, las llamadas que no obtuvieron respuesta y las respuestas que no puede leer.

## `PREVIEW_CACHE_MAX_MB` {: #preview-cache-max-mb }

Memoria, en MB, de la caché de vistas previas de imágenes, para cada proceso del servidor.

**Valor predeterminado**: `50`.
