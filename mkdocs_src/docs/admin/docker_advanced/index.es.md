# 🐳 Guía avanzada de Docker

Para quien personaliza el despliegue de Docker, compila su propia imagen o hace tareas de mantenimiento en el contenedor.
Para una primera instalación, empieza por la [Guía de instalación](../../user/installation.md).

Dos archivos Compose:

| Archivo | Imagen que ejecuta |
| --- | --- |
| `docker-compose.prod.yml` | La imagen oficial de GHCR. La guía de instalación lo guarda como `docker-compose.yml`. |
| `docker-compose.yml`, en el repositorio | Una imagen que compilas tú mismo con `./dev.py docker build`. |

Dónde se ejecutan los comandos de estas páginas:

| Comando | Dónde |
| --- | --- |
| `docker compose …` | En el host, en la carpeta que contiene `docker-compose.yml` y `.env`. No hace falta una copia del repositorio. |
| `./dev.py docker …` | En el host, en la raíz de una copia del repositorio. |
| `./dev.py docker exec <cmd>` | Desde la copia del repositorio; el comando se ejecuta **dentro del contenedor en marcha** ([detalles](commands.md#docker-exec)). |
| `docker compose run --rm librefolio …` | En la carpeta de `docker-compose.yml`, con el servidor detenido: un contenedor de un solo uso ([correcciones](post_migration.md#post-migration-fixes)). |

---

## 📚 Las páginas de esta guía {: #pages }

- 📄 **[El archivo Compose](compose.md)** — qué establece `docker-compose.yml`, qué valor prevalece, el directorio de datos, cómo personalizarlo, variables de entorno
- 👤 **[Usuario y permisos](permissions.md)** — quién es propietario de los archivos de `LibreFolio-data/`, y cómo hacer coincidir el usuario del host
- 🛠️ **[Comandos de Docker](commands.md)** — compilar y ejecutar la imagen, `docker exec`, modo de pruebas
- 📈 **[Monitorizar LibreFolio](monitoring.md)** — la comprobación `/api/v1/system/ready` para Uptime Kuma o un orquestador
- 🩹 **[Correcciones posteriores a la migración](post_migration.md)** — las reparaciones en cada arranque, y cómo ejecutarlas con el servidor detenido
- 💾 **[Copia de seguridad de la base de datos](database_backup.md)** — una copia coherente de la base de datos, con o sin parada
- ✅ **[Verificar la imagen que descargas](verify_image.md)** — comprueba que una imagen procede de la cadena de LibreFolio

---

## ⚠️ Requisitos previos {: #prerequisites }

1. **Grupo de Docker (Linux)**, para usar Docker sin `sudo`. En el host:

    ```bash
    sudo usermod -aG docker $USER
    ```

    Después cierra sesión y vuelve a iniciarla, o ejecuta `newgrp docker`. Sin esto, todos los comandos `docker` y `docker compose` fallan con un error de permisos.

2. **Archivo `.env`**, junto al archivo Compose. `./dev.py docker build` se niega a continuar sin él. En una copia del repositorio:

    ```bash
    cp .env.example .env
    $EDITOR .env          # review and customize parameters
    ```

---

## 🏗️ Arquitectura {: #architecture }

La imagen es **solo de ejecución**: la aplicación web (SvelteKit) y la documentación (MkDocs) se compilan en el host y se copian en ella; `./dev.py docker build` lo hace por ti.
Etapas de compilación, contenido y arranque: [Resumen de la arquitectura → Imagen de Docker](../../developer/architecture/overview/docker.md#docker-image).

---

## 🏭 Consideraciones de producción {: #production-considerations }

Antes de usar LibreFolio en serio: [personaliza el archivo Compose](compose.md#1-customizing-docker-composeyml), define las [variables de entorno](compose.md#4-environment-variables), planifica la [copia de seguridad de la base de datos](database_backup.md) y [verifica la imagen](verify_image.md). Después, exponla:

### 🔒 Seguridad y exposición (Tailscale y proxy inverso) {: #2-security-and-exposure-tailscale-and-reverse-proxy }

| Vía | Cuándo | Guía |
| --- | --- | --- |
| <span class="lf-recommended"></span>**Tailscale** (recomendada, la más sencilla) | HTTPS automático, sin puertos del router ni DNS público | [Guía de exposición con Tailscale](../service_exposure.md) |
| **Proxy inverso clásico** (Nginx, Traefik) | Ya tienes una infraestructura web, certificados SSL/TLS propios, varias aplicaciones en un servidor, cabeceras de seguridad personalizadas o limitación de peticiones | Más abajo |

Una vez expuesto, [Comprobar la seguridad de la conexión](../connection_checks.md) muestra cómo verificar que los usuarios se conectan de forma segura y, [detrás de un proxy inverso](../connection_proxy/index.md#reverse-proxy), que la cookie de sesión es `Secure`.

Detrás de un proxy inverso clásico, **en `.env`** indica también en qué proxy confiar (`FORWARDED_ALLOW_IPS`) o qué cabecera contiene la dirección del visitante (`LIBREFOLIO_CLIENT_IP_HEADER`): de lo contrario LibreFolio ve a todos los visitantes con la dirección del proxy, y la registra así en el registro y en las comprobaciones de seguridad. Consulta [La dirección del visitante](../connection_proxy/visitor_address.md#client-address).

En la configuración del proxy, no vuelvas a comprimir: LibreFolio ya comprime con gzip (JSON de la API, JavaScript y CSS, páginas de la documentación) y envía tal cual las imágenes y el flujo en directo de la búsqueda de activos.

---

## 🔗 Relacionado {: #related }

- 📄 **[Guía de instalación](../../user/installation.md)** — Primera instalación, variantes de la imagen
- 📄 **[Herramientas de línea de comandos](../cli_tools/index.md)** — Aplicar migraciones, correcciones posteriores a la migración
- 📄 **[Copias de seguridad](../cli_backup/docker.md#backup-docker)** — Copia de seguridad con Docker
- 📄 **[Estructura del sistema de archivos](../filesystem.md)** — Qué respaldar
- 📄 **[Comprobar la seguridad de la conexión](../connection_checks.md)** — Detrás de un proxy inverso, la dirección del visitante
