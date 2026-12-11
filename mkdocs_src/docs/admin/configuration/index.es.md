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

Una línea `PORTFOLIO_BASE_CURRENCY` en el archivo `.env` se ignora: los usuarios nuevos parten de la **Divisa predeterminada** de la [Configuración Global](../settings/index.md).

---

## 🔝 Qué valor prevalece {: #which-value-wins }

De mayor a menor prioridad:

1. Las opciones `--host`, `--port` y `--data-dir` de `./dev.py server`.
2. Las variables establecidas en el shell.
3. El archivo `.env`.
4. Los valores predeterminados que se indican en esta página.

Con Docker Compose, el bloque `environment:` de `docker-compose.yml` prevalece sobre `.env`: fija `HOST`, `LIBREFOLIO_DATA_DIR` y, dentro del contenedor, `PORT=6040` (tu `PORT` sigue estableciendo el puerto del host). Consulta [Docker avanzado](../docker_advanced/compose.md#resolution-priority).

Para una [configuración de plugin](../configuration_secrets/plugin_settings.md#plugin-settings), de mayor a menor prioridad:

1. Su variable: `LIBREFOLIO_PLUGIN_…` antes que el nombre anterior del plugin para ella, y cada una antes que su forma `_FILE`.
2. El valor guardado dentro de LibreFolio.
3. El valor predeterminado del plugin.

Una variable con un valor incorrecto sigue prevaleciendo y deja el plugin sin configurar. Una configuración personal no tiene variable: el valor guardado por el usuario y, después, el predeterminado.

---

## 📂 Dónde van los datos {: #where-the-data-goes }

- **Producción**: `backend/data/prod/`, o `LIBREFOLIO_DATA_DIR`. Contiene la base de datos (`sqlite/app.db`), `custom-uploads/`, `broker_reports/`, `logs/` y, una vez que LibreFolio ha creado la [clave de instancia](../configuration_secrets/instance_key.md#instance-key), `secrets/`.
- **Pruebas**: `backend/data/test/`, o `LIBREFOLIO_TEST_DATA_DIR`. La misma estructura, mantenida aparte.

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
