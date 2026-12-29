# 📝 Configuración

Las opciones de arranque de LibreFolio están en un archivo `.env`: puertos, la carpeta de datos, el registro, las sesiones de inicio de sesión, las altas, los secretos y algunas funciones opcionales.

**Dónde va**: en el archivo `.env` de la carpeta de LibreFolio (la raíz del proyecto; con Docker, la carpeta de `docker-compose.yml`). Con Docker, las mismas variables también funcionan en el bloque `environment:` de `docker-compose.yml`, que prevalece sobre `.env`. LibreFolio lee `.env` al arrancar.

Las opciones que cambias desde dentro de la aplicación son, en cambio, la [Configuración Global](../settings/index.md).

!!! info "📚 Esta guía se reparte en varias páginas"

    - [Configuración: secretos y configuración de plugins](../configuration_secrets/index.md): las opciones que son secretas, cómo leerlas desde archivos, la clave de instancia y la configuración de los plugins.
    - [Configuración: comprobaciones y protecciones](../configuration_security/index.md): lo que LibreFolio comprueba al arrancar, las protecciones del navegador (Content-Security-Policy, protección de marcos) y cómo se detiene.
    - [Configuración: cuentas y búsqueda de activos](../configuration_accounts/index.md): quién puede registrarse, el límite de inicios de sesión fallidos, el administrador inicial, el orden de los proveedores de precios en la búsqueda y la búsqueda web.

---

## 🔧 Crear el archivo `.env` {: #create-the-env-file }

**En la carpeta de LibreFolio**, desde un terminal:

1. Copia el archivo de ejemplo:

    ```bash
    cp .env.example .env
    ```

    Obtienes un `.env` con todas las opciones, agrupadas según lo que hacen. Con la imagen de Docker precompilada, la guía de [instalación con Docker](../../user/installation.md) descarga la misma muestra como `.env`.

2. Edita los valores que necesites. Una opción comentada, como `# SESSION_COOKIE_SECURE=auto`, muestra su valor predeterminado: elimina el `#` solo para cambiar el valor. Los nombres distinguen entre mayúsculas y minúsculas.

3. Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

---

## ✏️ Opciones principales {: #main-options }

**Dónde**: en el `.env` de LibreFolio, o en el entorno del contenedor (bloque `environment:` de `docker-compose.yml`). Luego reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

Un valor del tipo incorrecto o fuera de rango detiene el servidor al arrancar con un error. Las excepciones se indican bajo cada opción, con lo que aparece en el registro.

| Página | Opciones |
| --- | --- |
| [Servidor, datos y registros](server.md) | [`PORT`](server.md#port), [`TEST_PORT`](server.md#test-port), [`LIBREFOLIO_DATA_DIR`](server.md#librefolio-data-dir), [`LIBREFOLIO_WORK_DIR`](server.md#librefolio-work-dir), [`LIBREFOLIO_CACHE_DIR`](server.md#librefolio-cache-dir), [`SQLITE_TMPDIR`](server.md#sqlite-tmpdir), [`LOG_LEVEL`](server.md#log-level), [`PREVIEW_CACHE_MAX_MB`](server.md#preview-cache-max-mb), [`LIBREFOLIO_AI_EXPORT_PROCESSES`](server.md#librefolio-ai-export-processes) |
| [Sesiones de inicio de sesión y proxies inversos](sessions.md) | [`JWT_SECRET`](sessions.md#jwt-secret), [`SESSION_COOKIE_SECURE`](sessions.md#session-cookie-secure), [`LIBREFOLIO_CLIENT_IP_HEADER`](sessions.md#librefolio-client-ip-header) |
| [Protecciones del navegador y documentación de la API](protections.md) | [`LIBREFOLIO_FRAME_PROTECTION`](protections.md#librefolio-frame-protection), [`LIBREFOLIO_FRAME_ANCESTORS`](protections.md#librefolio-frame-ancestors), [`LIBREFOLIO_CSP_REPORT_ONLY`](protections.md#librefolio-csp-report-only), [`LIBREFOLIO_API_DOCS`](protections.md#librefolio-api-docs) |
| [Enlaces de la instancia: soporte, términos de servicio, privacidad](instance_links.md) | [`LIBREFOLIO_SUPPORT_URL`](instance_links.md#librefolio-support-url), [`LIBREFOLIO_TOS_URL`](instance_links.md#librefolio-tos-url), [`LIBREFOLIO_PRIVACY_URL`](instance_links.md#librefolio-privacy-url) |
| [Copias de seguridad y espacio](backup_space.md) | [`LIBREFOLIO_BACKUP_MAX_UPLOAD_MB`](backup_space.md#librefolio-backup-max-upload-mb), [`LIBREFOLIO_BACKUP_MAX_RESTORE_MB`](backup_space.md#librefolio-backup-max-restore-mb), [`LIBREFOLIO_BACKUP_RECIPIENTS`](backup_space.md#librefolio-backup-recipients), [`LIBREFOLIO_STORAGE_LIMIT_MB`](backup_space.md#librefolio-storage-limit-mb) |
| [Proveedores de precios e importaciones de brókeres](providers.md) | [`LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS`](providers.md#librefolio-provider-cooldown-base-seconds), [`LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS`](providers.md#librefolio-provider-cooldown-max-seconds), [`LIBREFOLIO_PROBE_RATE_LIMIT`](providers.md#librefolio-probe-rate-limit), [`LIBREFOLIO_BRIM_PREWARM`](providers.md#librefolio-brim-prewarm) |
| [Correo electrónico](email.md) | `LIBREFOLIO_SMTP_*` y `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS`: el servidor SMTP, su usuario, el remitente, los límites por hora |
| [Workers del motor de riesgo — configuración avanzada](risk_workers.md) | [`RISK_SIMULATION_WORKERS`](risk_workers.md#risk-simulation-workers), [`RISK_OPTIMIZATION_WORKERS`](risk_workers.md#risk-simulation-workers), [`RISK_SIMULATION_QUEUE_CAPACITY`](risk_workers.md#risk-simulation-queue-capacity), [`RISK_OPTIMIZATION_QUEUE_CAPACITY`](risk_workers.md#risk-simulation-queue-capacity), [`RISK_SIMULATION_TIMEOUT_SECONDS`](risk_workers.md#risk-simulation-timeout-seconds), [`RISK_OPTIMIZATION_TIMEOUT_SECONDS`](risk_workers.md#risk-simulation-timeout-seconds), [`RISK_SIMULATION_IDLE_TIMEOUT_SECONDS`](risk_workers.md#risk-simulation-idle-timeout-seconds), [`RISK_OPTIMIZATION_IDLE_TIMEOUT_SECONDS`](risk_workers.md#risk-simulation-idle-timeout-seconds) |

Una línea `PORTFOLIO_BASE_CURRENCY` en el archivo `.env` se ignora: los usuarios nuevos parten de la **Divisa predeterminada** de la [Configuración Global](../settings/index.md).

Las variables que `./dev.py` y Docker Compose establecen por ti: [Parámetros establecidos por las herramientas](tool_parameters.md).

---

## 🔝 Qué valor prevalece {: #which-value-wins }

De mayor a menor prioridad:

1. Las opciones `--host`, `--port` y `--data-dir` de `./dev.py server`.
2. Las variables establecidas en el shell.
3. El archivo `.env`.
4. Los valores predeterminados que se indican en esta página.

Con Docker Compose, el bloque `environment:` de `docker-compose.yml` prevalece sobre `.env`: fija `HOST`, `LIBREFOLIO_DATA_DIR` y, dentro del contenedor, `PORT=6040` (tu `PORT` sigue estableciendo el puerto del host). Consulta [Docker avanzado](../docker_advanced/compose.md#resolution-priority).

Para una [configuración de plugin](../configuration_secrets/plugin_settings.md#plugin-settings), de mayor a menor prioridad:

1. Su variable: `LIBREFOLIO_PLUGIN_…` antes que el otro nombre del plugin para ella, y cada una antes que su forma `_FILE`.
2. El valor guardado dentro de LibreFolio.
3. El valor predeterminado del plugin.

Una variable con un valor incorrecto sigue prevaleciendo y deja el plugin sin configurar. Una configuración personal no tiene variable: el valor guardado por el usuario y, después, el predeterminado.

---

## 📂 Dónde van los datos {: #where-the-data-goes }

- **Producción**: `backend/data/prod/`, o `LIBREFOLIO_DATA_DIR`. Contiene la base de datos (`sqlite/app.db`), `custom-uploads/`, `broker_reports/`, `logs/` y, una vez que LibreFolio ha creado la [clave de instancia](../configuration_secrets/instance_key.md#instance-key), `secrets/`.
- **Pruebas**: `backend/data/test/`, o `LIBREFOLIO_TEST_DATA_DIR`. La misma estructura, mantenida aparte.
- **Trabajo y caché**: fuera del directorio de datos, en la carpeta temporal del sistema, o `LIBREFOLIO_WORK_DIR` y `LIBREFOLIO_CACHE_DIR`.

[Estructura del sistema de archivos](../filesystem.md) detalla cada carpeta y cómo hacer una copia de seguridad de ella.

---

## 🔗 Relacionado {: #related }

- 📄 **[Configuración: secretos y configuración de plugins](../configuration_secrets/index.md)** — Secretos, configuración de plugins
- 📄 **[Configuración: comprobaciones y protecciones](../configuration_security/index.md)** — Comprobaciones de arranque, protecciones del navegador, detención del servidor
- 📄 **[Configuración: cuentas y búsqueda de activos](../configuration_accounts/index.md)** — Cuentas y altas, el orden de los proveedores de precios en la búsqueda, opcional: búsqueda web de nuevos activos
- ⚙️ **[Configuración Global](../settings/index.md)** — Opciones que se cambian desde dentro de la aplicación
- 🐳 **[Docker avanzado](../docker_advanced/index.md)** — Archivo Compose, volúmenes, ID de usuario y de grupo
- 🧑‍💻 Para desarrolladores: **[Sistema de configuración](../../developer/architecture/settings/index.md)** — Cómo se cargan estos valores
- 🔒 Para desarrolladores: **[Arquitectura de seguridad](../../developer/architecture/security/index.md)** — Secretos, la clave de instancia, las comprobaciones de arranque y el límite de inicios de sesión fallidos
- 🧩 Para desarrolladores: **[Configuración de plugins](../../developer/architecture/patterns/plugin_settings/index.md)** — Cómo declaran los plugins su configuración y cómo se protegen los secretos
