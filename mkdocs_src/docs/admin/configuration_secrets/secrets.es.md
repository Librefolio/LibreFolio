# 🔐 Secretos {: #secrets }

**Dónde**: en el `.env` de LibreFolio o en el entorno del contenedor (bloque `environment:` de `docker-compose.yml`). Cada secreto también se puede leer desde un archivo, con su variable `_FILE` ([Secretos en archivos](#secret-files)). Trátalos con la misma privacidad que la base de datos.

| Secreto | Desde un archivo | Qué es |
| --- | --- | --- |
| `JWT_SECRET` | `JWT_SECRET_FILE` | La clave que firma las sesiones de inicio de sesión, en las [opciones principales](../configuration/index.md). |
| `LIBREFOLIO_INSTANCE_KEY` | `LIBREFOLIO_INSTANCE_KEY_FILE` | La [clave de instancia](instance_key.md#instance-key). Sin definir: LibreFolio crea una en el directorio de datos. |
| `LIBREFOLIO_WEB_LINK_FINDER_API_KEY` | `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` | La clave de un servicio de búsqueda de pago, para el motor `apikey` de la [búsqueda web](../configuration_accounts/web_search.md#optional-web-search-for-new-assets). |
| `LIBREFOLIO_SMTP_PASSWORD` | `LIBREFOLIO_SMTP_PASSWORD_FILE` | La contraseña del servidor SMTP que envía los correos de LibreFolio: [Correo electrónico](../email/index.md). |
| `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` | `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` | El token del enlace de configuración del administrador inicial: [El administrador inicial](../configuration_accounts/initial_admin.md#initial-admin). |
| `LIBREFOLIO_OIDC_CLIENT_SECRET` | `LIBREFOLIO_OIDC_CLIENT_SECRET_FILE` | El secreto del cliente de LibreFolio en tu proveedor de acceso: [SSO](../configuration_accounts/sso.md#librefolio-oidc-client-secret). |

Un plugin puede tener secretos propios, como la clave de API de una fuente de datos de pago: [Configuración de los plugins](plugin_settings.md#plugin-settings).

---

## 📄 Secretos en archivos {: #secret-files }

Añade `_FILE` al nombre del secreto y proporciona la ruta de un archivo que lo contenga, por ejemplo `/run/secrets/jwt_secret`. Así entregan sus secretos Docker y Kubernetes: el secreto queda fuera de `.env` y fuera del entorno del contenedor.

Reglas del archivo:

- El secreto es el texto del archivo, sin los saltos de línea del final y sin la marca de orden de bytes que algunos editores de Windows ponen al principio. Cualquier otro espacio cuenta, también al principio y al final.
- Una ruta relativa parte de la carpeta del proyecto.
- Si un secreto o su variable `_FILE` están vacíos o contienen solo espacios, se consideran no definidos: un espacio suelto nunca se usa como clave.
- Define una de las dos. Si ambas están definidas, prevalece la variable en sí, se ignora el archivo y el registro de inicio muestra una [advertencia](../configuration_security/startup_checks.md#startup-checks).
- `.env` funciona tanto con `./dev.py` como con Docker Compose (`env_file: .env`): ambos ponen sus valores en el entorno, donde los lee LibreFolio.

Si el archivo no proporciona el secreto:

| Variable | Cuándo se lee | Si el archivo no proporciona el secreto |
| --- | --- | --- |
| `JWT_SECRET_FILE`, `LIBREFOLIO_INSTANCE_KEY_FILE`, `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` | al inicio | **El servidor se detiene al inicio.** El error indica el nombre de la variable y la ruta, nunca el secreto. Esto cubre un archivo que falta, no se puede leer, está vacío o en blanco (solo espacios y saltos de línea), no es texto UTF-8 o es mayor de 64 KiB. |
| `LIBREFOLIO_OIDC_CLIENT_SECRET_FILE` | al inicio, solo cuando `LIBREFOLIO_OIDC_ISSUER` está definido | **El servidor se detiene al inicio**, como arriba. |
| `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` | solo cuando una búsqueda usa el motor `apikey` | El servidor no se detiene: la búsqueda continúa sin la búsqueda web, con una advertencia en el registro (`web_link_finder: …; disabling`); la búsqueda propia de los proveedores sigue funcionando. |
| `LIBREFOLIO_SMTP_PASSWORD_FILE` | solo cuando `LIBREFOLIO_SMTP_HOST` está definido | El servidor no se detiene: el correo electrónico permanece desactivado, con un error en el registro (`Email configuration cannot be used: email stays off`). |

??? example "🐳 Un secreto de Docker con Docker Compose"

    1. **Desde un terminal, en la carpeta de `docker-compose.yml`**, guarda una nueva clave en un archivo:

        ```bash
        python3 -c "import secrets; print(secrets.token_urlsafe(64))" > jwt_secret.txt
        ```

        Obtienes `jwt_secret.txt` junto a `docker-compose.yml`.

    2. **Desde un terminal**, haz que el usuario de la imagen pueda leer el archivo, `1000:1000` para la oficial ([Docker avanzado](../docker_advanced/index.md)):

        ```bash
        sudo chown 1000:1000 jwt_secret.txt
        sudo chmod 600 jwt_secret.txt
        ```

        Compose monta el archivo en el contenedor tal como está en el host, incluidos el propietario y los permisos: si el usuario de la imagen no puede leerlo, el servidor se detiene al inicio con el mensaje `cannot be read` referido al archivo.

    3. **En `docker-compose.yml`**, añade las líneas marcadas y deja el resto del servicio tal como está:

        ```yaml
        services:
          librefolio:
            environment:
              - LIBREFOLIO_DATA_DIR=/app/backend/data/prod-docker
              - HOST=0.0.0.0
              - JWT_SECRET_FILE=/run/secrets/jwt_secret  # added
            secrets:                                     # added
              - jwt_secret                               # added
        secrets:                                         # added
          jwt_secret:                                    # added
            file: ./jwt_secret.txt                       # added
        ```

    4. **En `.env`**, si alguna línea da un valor a `JWT_SECRET`, elimínala: prevalecería sobre el archivo. Una línea `JWT_SECRET=` vacía no hace daño.

    5. Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

    Los archivos de `LIBREFOLIO_INSTANCE_KEY_FILE`, `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` y `LIBREFOLIO_SMTP_PASSWORD_FILE` se montan de la misma manera; qué hace cada variable cuando el archivo no proporciona el secreto: la tabla de [Secretos en archivos](#secret-files).
