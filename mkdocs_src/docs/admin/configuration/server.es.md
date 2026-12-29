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

## `LIBREFOLIO_WORK_DIR` {: #librefolio-work-dir }

Carpeta de los archivos que una copia de seguridad o una comprobación de restauración necesita solo mientras se ejecuta: la copia de la base de datos, el archivo que se está construyendo, un archivo subido. Defínela cuando la carpeta predeterminada esté en RAM o en un disco con poco espacio para una copia de seguridad. Consulta [La carpeta de trabajo](../filesystem.md#work-folder).

**Valor predeterminado**: `librefolio-<user id>/` en la carpeta temporal del sistema (`TMPDIR`, o si no `/tmp`), como `/tmp/librefolio-1000/`: cada usuario de la máquina tiene la suya.

- 📁 LibreFolio añade una subcarpeta por instancia, ocho caracteres calculados a partir de la ruta del directorio de datos: dos instancias en una máquina nunca comparten una.
- 🔒 Una ruta absoluta, nunca dentro del directorio de datos ni una carpeta que lo contenga. Debe ser una carpeta real (no un enlace), propiedad del usuario con el que se ejecuta LibreFolio, con permisos `0700`; LibreFolio la crea así cuando falta.
- ⛔ Una carpeta que incumple una regla detiene el servidor al iniciar. El registro nombra la carpeta y la variable que hay que cambiar.

!!! warning "🧠 Una carpeta temporal en RAM"

    En muchos sistemas Linux `/tmp` es un disco en RAM (`tmpfs`): ejecuta `findmnt /tmp` para verlo. Allí una copia de seguridad grande llena la memoria de la máquina. Apunta `LIBREFOLIO_WORK_DIR` a una carpeta en disco que el usuario de LibreFolio pueda crear, como `/home/librefolio/work`, o créala antes, propiedad de ese usuario, con `chmod 700`.

## `LIBREFOLIO_CACHE_DIR` {: #librefolio-cache-dir }

Carpeta de las copias que LibreFolio puede volver a descargar, como las fuentes de la vista previa de PDF. Consulta [La carpeta de caché](../filesystem.md#cache).

**Valor predeterminado**: `librefolio-cache-<user id>/` en la carpeta temporal del sistema (`TMPDIR`, o si no `/tmp`).

La misma subcarpeta por instancia y las mismas reglas que [`LIBREFOLIO_WORK_DIR`](#librefolio-work-dir). LibreFolio nunca la vacía.

## `SQLITE_TMPDIR` {: #sqlite-tmpdir }

Carpeta de los archivos temporales que SQLite escribe para consultas grandes. Contienen tus datos, así que por defecto se quedan en el directorio de datos. Déjala sin definir. Consulta [`.sqlite-tmp/`](../filesystem.md#sqlite-tmp).

**Valor predeterminado**: _sin definir_: `.sqlite-tmp/` en el directorio de datos, vaciada en cada inicio.

Una carpeta que definas se usa tal cual: LibreFolio nunca la vacía.

## `LOG_LEVEL` {: #log-level }

Cuánto escribe el servidor en los registros: `TRACE`, `DEBUG`, `INFO`, `WARNING`, `ERROR` o `CRITICAL`.

**Valor predeterminado**: `INFO`.

En `DEBUG` o `TRACE`, la aplicación web también escribe en la consola del navegador cada llamada fallida al servidor, incluidas las rechazadas (una respuesta `4xx`); en los demás niveles, solo los errores del servidor, las llamadas que no obtuvieron respuesta y las respuestas que no puede leer.

## `PREVIEW_CACHE_MAX_MB` {: #preview-cache-max-mb }

Memoria, en MB, de la caché de vistas previas de imágenes, para cada proceso del servidor.

**Valor predeterminado**: `50`.

## `LIBREFOLIO_AI_EXPORT_PROCESSES` {: #librefolio-ai-export-processes }

El número máximo de procesos que una [Exportación IA](../../user/ai-export/index.md) puede usar para calcular los indicadores de tus activos, incluido el servidor. Con más procesos termina antes, pero usa más memoria y más CPU; `1` lo deja todo al servidor y es lo que menos CPU usa.

**Valor predeterminado**: _sin definir_: decide LibreFolio, según el número de activos, las CPU y la memoria libre.

- Es un tope: con un número más alto, LibreFolio sigue usando solo lo que la máquina puede dar.
- Cuando LibreFolio ve que sus CPU pertenecen a un solo núcleo de procesador, aunque sean dos, el servidor ya trabaja solo.
- `2` es el servidor y otro proceso trabajando. A partir de `3`, un proceso más reparte el trabajo sin calcular: con `4` ves cinco.
- Un texto, `0` o un número negativo se escribe en el registro al arrancar y no cuenta.
