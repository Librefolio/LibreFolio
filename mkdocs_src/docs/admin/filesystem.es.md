# 📂 Estructura del sistema de archivos

Todo lo que almacena LibreFolio vive en un único **directorio de datos**: la base de datos, los archivos subidos, los informes del bróker, los registros y la clave de instancia.
Conocerlo es todo lo que necesitas para las copias de seguridad y el mantenimiento. Lo que una copia de seguridad necesita solo mientras se ejecuta, y las copias que se pueden volver a descargar, viven fuera de él: [Carpetas fuera del directorio de datos](#outside-folders).

**Dónde está.** En el resto de la página, `<data>` es esta carpeta:

| Instalación | `<data>` en el host | `<data>` dentro del contenedor |
| --- | --- | --- |
| Host (Pipenv) | `backend/data/prod/` en la carpeta del proyecto, o la ruta en `LIBREFOLIO_DATA_DIR` | — |
| Docker Compose | `LibreFolio-data/` junto a `docker-compose.yml` | `/app/backend/data/prod-docker` |

---

## 🗂️ Estructura de directorios

```text
backend/data/
├── 📂 prod/                          # Production data (default)
│   ├── 🗃️ sqlite/
│   │   └── 📄 app.db                 # Main SQLite database (WAL mode)
│   ├── 🖼️ custom-uploads/            # Files uploaded in the app
│   ├── 📊 broker_reports/
│   │   ├── 📥 uploaded/              # Reports waiting to be read
│   │   ├── ✅ parsed/                # Reports read successfully
│   │   └── ❌ failed/                # Reports that could not be read
│   ├── 📝 logs/                      # Application log files
│   ├── 💾 backups/                   # Backups kept by LibreFolio, one folder each
│   ├── ♻️ .restore/                  # Created by a restore check, not part of any backup
│   ├── 🎭 scenario_catalog/          # Optional: your own stress scenarios
│   ├── 🧮 .sqlite-tmp/               # SQLite's temporary files, emptied at every start
│   ├── 🔐 secrets/                   # Created when LibreFolio first needs the key
│   │   └── 🔑 instance.key           # The instance key: back it up, never change it
│   ├── 📋 scheduler_state.json       # Scheduled syncs: last run, pending retry
│   ├── 🕒 data_changed.json          # When your data last changed, not part of any backup
│   ├── 🚦 attempt_limits.sqlite3     # Recent attempts the limits count, not part of any backup
│   └── 🎫 panel_tickets.sqlite3      # Only with a hosting panel: tickets already used
│
└── 🧪 test/                          # Test data (completely isolated)
    ├── 🗃️ sqlite/app.db
    ├── 🖼️ custom-uploads/
    ├── 📊 broker_reports/
    └── 📝 logs/
```

| Carpeta | Qué contiene | Quién lo escribe o lo lee |
| --- | --- | --- |
| 🗃️ `sqlite/` | `app.db`: usuarios, brókers, transacciones, activos, precios, tipos de cambio, configuración | El servidor |
| 🖼️ `custom-uploads/` | Archivos subidos en la aplicación (como los de la página **Archivos**) y avatares predeterminados | La aplicación |
| 📊 `broker_reports/` | Los informes del bróker subidos, ordenados por estado y luego por bróker | La importación |
| 📝 `logs/` | `librefolio.log` y sus archivos semanales | El servidor escribe, tú lees |
| 💾 `backups/` | Las copias de seguridad conservadas en el servidor, una carpeta cada una | Copia de seguridad y restauración |
| 🎭 `scenario_catalog/` | Tus propios escenarios de estrés, si has añadido alguno | Tú |
| 🧮 `.sqlite-tmp/` | Archivos temporales de SQLite, durante consultas grandes | El servidor y la línea de comandos |
| 🔐 `secrets/` | `instance.key`, la clave de instancia | LibreFolio, la primera vez que necesita la clave |
| ♻️ `.restore/` | Los informes de los archivos comprobados para una restauración, la restauración en espera del siguiente arranque | Restauración |
| 📋 `scheduler_state.json` | Última ejecución y reintento pendiente de las sincronizaciones programadas | Las sincronizaciones programadas |
| 🕒 `data_changed.json` | Cuándo cambiaron tus datos por última vez, para que un servicio de alojamiento sepa si debe copiarlos de nuevo (con su archivo de bloqueo vacío `.data_changed.lock`) | El servidor y la línea de comandos |
| 🚦 `attempt_limits.sqlite3` | Los inicios de sesión fallidos y los correos recientes que cuentan los límites (archivo SQLite pequeño, `0600`) | El servidor, en el primer inicio de sesión o correo |
| 🎫 `panel_tickets.sqlite3` | El registro de tickets ya aceptados de un panel de alojamiento (archivo SQLite pequeño, `0600`) | El servidor, en el primer uso de un ticket de panel |

---

## 📖 Qué hay en cada directorio

### 🗃️ `sqlite/`

- 📎 `app.db-wal` y `app.db-shm`: archivos de trabajo de SQLite (modo WAL), presentes mientras se ejecuta el servidor. Nunca copies `app.db` solo mientras el servidor está en marcha.
- 🔒 `app.db.migrate.lock`: archivo vacío usado al arrancar y por los comandos `db` que cambian la base de datos, para que un solo proceso a la vez la cree o la migre; déjalo en su sitio.
- 🔒 `app.db.post-migration.lock`: archivo vacío usado al arrancar; déjalo en su sitio.
- 🗑️ `app.db.pre-<fix>-<UTC time>.bak`: copia que se conserva tras un [arreglo posterior a la migración](cli_tools/post_migration_fixes.md#post-migration-fixes) fallido. Bórrala cuando ya no la necesites.

### 🖼️ `custom-uploads/`

Cada archivo tiene un nombre aleatorio y un `.json` junto a él que lo describe: mantén las parejas juntas.

### 📊 `broker_reports/`

Un informe pasa de `uploaded/` a `parsed/` o `failed/`: el original siempre está en uno de los tres. Dentro de cada uno hay una carpeta `broker_<id>/` por bróker, que contiene el informe como `<uuid>.<ext>` con un `<uuid>.json` junto a él.

- **📥 `uploaded/`** — en espera de ser leído
- **✅ `parsed/`** — leído correctamente
- **❌ `failed/`** — no se pudo leer; se conserva para que puedas comprobar por qué

### 📝 `logs/`

- 📄 `librefolio.log`: un registro JSON por línea; el servidor también imprime el registro en la consola.
- 🗓️ Cada lunes (UTC) el archivo se archiva y se comprime (`.gz`); se conservan los últimos 52 archivos, un año.

**Cuánto escribir.** En el **`.env`** de LibreFolio (valor predeterminado `INFO`):

```env
LOG_LEVEL=INFO
```

??? info "📶 Niveles de log — qué registra cada uno"

    Cada nivel también registra todos los más graves.

    | Nivel | Qué captura |
    |-------|-------------|
    | 🔬 `TRACE` | Datos granulares de alta frecuencia: tipos de cambio individuales analizados, puntos de precio por activo |
    | 🐛 `DEBUG` | Detalles internos de funcionamiento: qué proveedor se usó, resultados intermedios, decisiones algorítmicas |
    | ℹ️ `INFO` *(predeterminado)* | Operaciones significativas del usuario: sincronización completada, importación, inicio de sesión, recurso creado/eliminado |
    | ⚠️ `WARNING` | Anomalías recuperables: fallback activado, datos opcionales ausentes, modo degradado |
    | ❌ `ERROR` | Errores controlados: operaciones fallidas, corrupción de datos, proveedor inaccesible |
    | 💀 `CRITICAL` | Errores fatales que detienen el proceso |

    - **Producción**: `LOG_LEVEL=INFO` — señal limpia, sin ruido
    - **Solución de problemas**: `LOG_LEVEL=DEBUG` — ve lo que el sistema está decidiendo
    - **Depuración profunda de FX/precios**: `LOG_LEVEL=TRACE` — ve cada punto de datos individual

**Cómo leer el log.** Cada línea es un objeto JSON: el mensaje en `event`, el nivel en `level`, la hora (UTC) en `timestamp`, la traza en `exception`.

Una línea escrita durante una petición lleva su `request_id`; cuando algo falla, el mismo id llega al navegador: la cabecera `X-Request-Id` de la respuesta, el cuerpo del error del servidor, la línea `[API]` en la consola del navegador (herramientas de desarrollador, **Consola**).

1. **Pide el id** al usuario que informa del error.
2. **En la carpeta `<data>/logs/`**, lee sus líneas con [jq](https://jqlang.org/):

    ```bash
    # Every line of one request
    jq -cR 'fromjson? | select(.request_id == "3f2a9c0d41b7e865")' librefolio.log

    # The errors, each followed by its traceback
    jq -rR 'fromjson? | select(.level == "ERROR" or .level == "CRITICAL") | "\(.timestamp) \(.request_id // "-") \(.event)", (.exception // empty)' librefolio.log
    ```

    Una línea de petición fallida indica el método y la ruta; nunca la cadena de consulta, las cabeceras ni el cuerpo.

- `fromjson?` omite las líneas que no son JSON, como las de las bibliotecas que usa LibreFolio.
- Semana archivada: `gzip -dc librefolio.log.2026-10-12.gz | jq -cR …`.

### ♻️ `.restore/`

Se crea la primera vez que se comprueba un archivo para una restauración, con permisos `0700`. Contiene los informes de los archivos comprobados y la restauración confirmada para el siguiente arranque; las copias abiertas están en la [carpeta de trabajo](#work-folder). Nunca forma parte de una [copia de seguridad](backup_restore/index.md): no lo toques.

La copia de seguridad previa que el inicio de una restauración hace antes de reemplazar los datos es una copia de seguridad ordinaria en `backups/`, con `pre-restore` en el nombre de su carpeta, que se elimina cuando la restauración se resuelve ([El inicio tras una restauración](backup_restore/next_start.md#what-changes)).

### 🚦 `attempt_limits.sqlite3` {: #attempt-limits }

Los intentos en los que se basan los límites de los [inicios de sesión fallidos](configuration_accounts/login_limit.md#login-limit) y de los [correos](configuration/email.md#librefolio-smtp-max-per-hour), conservados mientras cuentan. No contiene nombres de usuario, correos ni direcciones en forma legible. No está en una [copia de seguridad](backup_restore/index.md) y una restauración no lo toca; puede quedar fuera de una copia manual.

Si LibreFolio no puede usar el archivo, los límites se aplican igualmente, contados en memoria hasta que pueda, y el registro muestra una advertencia: *The file of the counted attempts cannot be used*.

### 🎫 `panel_tickets.sqlite3`

Solo está presente cuando un panel de alojamiento abre tu instancia. No está en una [copia de seguridad](backup_restore/index.md) y una restauración no lo toca; puede quedar fuera de una copia manual.

### 🧮 `.sqlite-tmp/` {: #sqlite-tmp }

SQLite escribe allí los archivos temporales de una consulta grande. Contienen tus datos, así que se quedan en el directorio de datos, con permisos `0700`. LibreFolio vacía la carpeta en cada inicio; con [`SQLITE_TMPDIR`](configuration/server.md#sqlite-tmpdir) definida, SQLite usa esa carpeta en su lugar.

### 🔐 `secrets/`

- 🔑 `instance.key` es la [clave de instancia](configuration_secrets/instance_key.md#instance-key), a partir de la cual LibreFolio deriva sus claves de cifrado. Si falta, LibreFolio lo trata como un primer uso: crea una clave nueva y lo que se cifró con la antigua ya no se puede leer.
- 🔒 Carpeta `0700`, archivo `0600`, propiedad del usuario que ejecuta LibreFolio. De lo contrario, el [registro de inicio](configuration_security/startup_checks.md#startup-checks) muestra una advertencia, o un error si LibreFolio no puede abrirlos.
- ⛔ Nunca edites, sustituyas ni borres el `instance.key` en uso. Si está dañado, o si LibreFolio ya ha sustituido una clave perdida por una nueva: detén LibreFolio y vuelve a poner tu copia antes de que alguien introduzca de nuevo un secreto de plugin; consulta [La clave de instancia](configuration_secrets/instance_key.md#instance-key).
- ♻️ Cuando restaures el directorio de datos, vuelve a poner `secrets/` con él antes de iniciar LibreFolio. Nunca inicies LibreFolio con datos restaurados sin su `secrets/`.
- ⚙️ Con la clave en `LIBREFOLIO_INSTANCE_KEY` o `LIBREFOLIO_INSTANCE_KEY_FILE`, LibreFolio no usa esta carpeta.

🔗 Para desarrolladores: [El directorio de datos en disco](../developer/architecture/database/data_directory.md#data-directory) — cada archivo, su formato y el código que lo escribe, incluido `scenario_catalog/`.

---

## 📁 Carpetas fuera del directorio de datos {: #outside-folders }

Dos carpetas no contienen nada que puedas perder, así que se quedan fuera del disco de tus datos. Cada una tiene una subcarpeta por instancia; dónde están y las reglas que siguen: [`LIBREFOLIO_WORK_DIR`](configuration/server.md#librefolio-work-dir) y [`LIBREFOLIO_CACHE_DIR`](configuration/server.md#librefolio-cache-dir).

### 🛠️ La carpeta de trabajo {: #work-folder }

Por defecto `/tmp/librefolio-<user id>/<instance>/`. Su carpeta `jobs/` contiene, mientras el trabajo se ejecuta:

- 💾 una copia de seguridad en construcción (`backup-<id>/`): la copia de la base de datos, el archivo y, para una copia segura o sellada, su `.lfbk` o `.tar`;
- ♻️ los archivos subidos para una comprobación de restauración (`upload/`), un archivo seguro descifrado para comprobarlo (`check-<id>/`) y la copia abierta de un archivo comprobado (`stage-<id>/`);
- 🔎 el archivo descifrado de `./dev.py backup inspect` (`inspect-<random>/`).

Cada inicio de LibreFolio vacía `jobs/`, salvo lo que una copia de seguridad o comprobación en curso aún usa y la copia de una restauración confirmada: una comprobación no confirmada no sobrevive a un reinicio. Un reinicio que vacía la propia carpeta de trabajo, como un contenedor recreado, pierde también la copia de una restauración confirmada, y su inicio la deshace (`stage_missing`). Una copia de seguridad conservada en el servidor se mueve a `backups/` una vez construida; una que no se conserva, como `backup create -o`, queda fuera del disco de tus datos. Cuánto espacio necesita una copia de seguridad, y dónde: [El espacio que necesita una copia de seguridad](backup_restore/space.md#backup-space).

### 🗄️ La carpeta de caché {: #cache }

Por defecto `/tmp/librefolio-cache-<user id>/<instance>/`.

- 🔤 `pdf-fonts/`: las fuentes de chino, japonés y coreano que la vista previa de PDF descarga en el primer uso; consulta [la política de seguridad de contenido](configuration_security/csp.md#csp).
- 🖼️ `icons/`: las copias de los iconos alojados en otros sitios (brókeres, activos, fuentes de datos, avatares), que la aplicación muestra desde aquí. LibreFolio la mantiene por debajo de 20 MB.

Borrar la carpeta no hace perder nada: las fuentes y los iconos se descargan de nuevo cuando una página los necesita. No forma parte de una [copia de seguridad](backup_restore/index.md).

!!! info "🐳 Con Docker"

    `/tmp` es el disco propio del contenedor, no la RAM: ambas carpetas desaparecen cuando se recrea el contenedor, por ejemplo en una actualización. Una carpeta del host montada para una de ellas debe pertenecer al usuario del contenedor ([Usuario y permisos](docker_advanced/permissions.md#user-and-permissions)), con permisos `0700`.

---

## 🌍 Variables de entorno

**Host, en el `.env` de LibreFolio**. Una ruta relativa parte de la carpeta del proyecto:

```env
LIBREFOLIO_DATA_DIR=/path/to/data        # production data directory
LIBREFOLIO_TEST_DATA_DIR=/path/to/test   # test data directory
```

**Docker Compose, en `docker-compose.yml`.** La ruta dentro del contenedor es fija: para mantener los datos en otro lugar del host, cambia el lado izquierdo del volumen.

```yaml
- ./LibreFolio-data:/app/backend/data/prod-docker
```

Las demás variables y el archivo `.env`: [Configuración](configuration/index.md).

---

## 💾 Copia de seguridad {: #backup }

La forma recomendada es un archivo de copia de seguridad, creado mientras LibreFolio sigue en funcionamiento: [Copia de seguridad, restauración y traslado de tu instancia](backup_restore/index.md).

```mermaid
flowchart LR
    subgraph A [En todos los archivos de copia de seguridad]
        DB["sqlite/app.db"]
        UP["custom-uploads/"]
        BR["broker_reports/"]
        SC["scenario_catalog/"]
    end
    subgraph S [Solo en un archivo seguro]
        K["secrets/instance.key"]
    end
    subgraph N [Nunca en un archivo]
        L["logs/"]
        C[".sqlite-tmp/"]
        B["backups/"]
        R[".restore/"]
        T["scheduler_state.json<br/>attempt_limits.sqlite3<br/>panel_tickets.sqlite3"]
    end
```

Un archivo contiene lo que no podrías recuperar; el resto se reconstruye o pertenece solo a este servidor. La clave de instancia solo entra en un archivo seguro, cifrada con su contraseña.

- **Desde la línea de comandos**, `./dev.py backup create`: un zip de la base de datos, los archivos subidos, los informes del bróker y los escenarios de estrés; de forma predeterminada, en una carpeta propia dentro de `<data>/backups/`. Consulta [Copia de seguridad de la instancia](cli_backup/index.md#backup) y, para el comando en el contenedor, [Copia de seguridad con Docker](cli_backup/docker.md#backup-docker).
- El archivo **deja fuera `secrets/`**, del que haces una copia de seguridad por separado ([Qué respaldar](#what-to-back-up)), a menos que lo hagas [seguro](backup_restore/secure.md#secure) con `--encrypt`: un archivo seguro contiene la clave de instancia que generó LibreFolio.
- La alternativa es copiar el directorio de datos a mano, como se muestra a continuación.

### 📦 Copia a mano {: #copy-by-hand }

1. **Detén el servidor**, para garantizar la consistencia de la base de datos.
2. **Desde la carpeta del proyecto**, copia todo el directorio de datos:

    ```bash
    # Stop the server first (to ensure database consistency)
    cp -r backend/data/prod/ /path/to/backup/librefolio-$(date +%Y%m%d)/
    ```

    Resultado: una copia completa y con fecha de `<data>`.

Esta copia, como la de Docker de abajo, también incluye `backups/`, con todas las copias de seguridad que LibreFolio conserva allí ([Copias de seguridad conservadas en el servidor](backup_restore/kept.md#kept-backups)): elimina primero las que ya no necesites, configura la [limpieza automática](backup_restore/kept.md#backup-cleanup) o deja la carpeta fuera.

### 🐳 Copia de seguridad con Docker

El directorio de datos es la carpeta `LibreFolio-data/` del host: no hay ningún comando de copia de Docker.

1. **Desde la carpeta de `docker-compose.yml`**, detén el contenedor, copia y reinicia:

    ```bash
    docker compose stop librefolio
    cp -r ./LibreFolio-data/ /path/to/backup/librefolio-$(date +%Y%m%d)/
    docker compose start librefolio
    ```

    Resultado: una copia consistente; el servidor permanece detenido solo durante la copia.

??? tip "🔄 Haz una copia de seguridad de la base de datos sin detener el servidor"

    La copia de seguridad en línea de SQLite crea una copia consistente mientras el servidor se ejecuta. Necesita la herramienta `sqlite3`:

    ```bash
    sqlite3 backend/data/prod/sqlite/app.db ".backup '/path/to/backup/app.db'"
    ```

    Con Docker, la base de datos es `./LibreFolio-data/sqlite/app.db`. Este comando copia solo la base de datos: copia las carpetas enumeradas abajo como de costumbre.

### ✅ Qué respaldar {: #what-to-back-up }

Como mínimo, haz copia de seguridad de:

1. **`sqlite/app.db`** — Todos tus datos (usuarios, transacciones, configuración, tipos de cambio)
2. **`custom-uploads/`** — Archivos subidos por el usuario (avatares, documentos)
3. **`broker_reports/`** — Los informes del bróker originales, por si necesitas volver a importarlos
4. **`scenario_catalog/`** — Tus propios escenarios de estrés, si has añadido alguno
5. **`secrets/`** — La clave de instancia, si LibreFolio la ha creado

!!! warning "🔑 Mantén `secrets/` con los datos y consérvalo en privado"

    Guarda `secrets/` junto con la base de datos y mantén las copias tan privadas como la base de datos. Nunca cambies ni borres la clave de instancia en uso: lo que está cifrado con ella ya no se podrá leer. Cuando restaures, vuelve a poner `secrets/` con los datos antes de iniciar LibreFolio.

    Solo el usuario que ejecuta LibreFolio puede abrir `secrets/`. Lo mismo ocurre con `backups/`, creada en el primer arranque, y `.restore/`, creada la primera vez que se comprueba un archivo para una restauración: LibreFolio crea ambas como `0700`, y los archivos de `backups/` como `0600`.

    Si `cp` informa de `Permission denied` en una de ellas, por ejemplo con Docker cuando tu usuario del host no es el del contenedor, copia como root y conserva los permisos: `sudo cp -a`. Borrar un archivo antiguo de `backups/` falla de la misma forma: usa `sudo rm`.

Si el almacenamiento es limitado, conserva al menos `sqlite/app.db`, que contiene todos los datos estructurados, y la pequeña carpeta `secrets/`: los archivos y los informes se pueden volver a subir si aún los tienes.
