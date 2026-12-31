# 🐳 Instalación con Docker (usuario)

<div class="lf-cloud-offer" hidden data-search-exclude markdown>

!!! tip "Esta guía es para instalar LibreFolio por tu cuenta"

    Es gratis y completo, y los datos se quedan en tu ordenador. Hace falta algo de práctica con Docker y la terminal; las actualizaciones y las copias de seguridad corren de tu cuenta.

    **¿Prefieres no ocuparte?** LibreFolio Cloud está pensado para eso: la misma app, pero de la instalación, las actualizaciones y las copias de seguridad nos ocupamos nosotros.

    [Quiero saber más](https://librefolio.eu/?da=guida){ .md-button .md-button--primary }

</div>

Esta guía instala LibreFolio con la imagen Docker oficial precompilada: la forma más sencilla y recomendada de ejecutarlo en casa.

Solo necesitas Docker: ni Python, ni Node.js, ni Pipenv, y nada que compilar.

🍓 La imagen oficial se publica para `amd64` y `arm64`, así que funciona de forma nativa, sin emulación, en una Raspberry Pi 4/5 (sistema operativo de 64 bits) y en los Mac con Apple Silicon (ARM de 32 bits no se publica).

---

## ✅ Requisitos previos

Instala **Docker**, que incluye Docker Compose, en el equipo que ejecutará LibreFolio:

=== "Linux"

    Sigue la guía oficial de Docker para tu distribución: [Instalar Docker Engine](https://docs.docker.com/engine/install/). En Debian y Ubuntu, la guía primero añade el repositorio de paquetes de Docker y luego instala:

    ```bash
    sudo apt-get update
    sudo apt-get install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
    ```

    !!! warning "Permisos del grupo Docker (Linux)"

        En Linux, tu usuario del sistema debe pertenecer al grupo `docker` para ejecutar comandos sin `sudo`:

        ```bash
        sudo usermod -aG docker $USER
        ```

        Después, **cierra la sesión y vuelve a iniciarla** (o ejecuta `newgrp docker`) para aplicar los cambios a tu sesión de terminal actual.

=== "macOS"

    Instala **Docker Desktop**:

    - [Descarga Docker Desktop para Mac](https://docs.docker.com/desktop/install/mac-install/) (Apple Silicon o Intel).
    - O bien, con Homebrew:

      ```bash
      brew install --cask docker-desktop
      ```

=== "Windows"

    Instala **Docker Desktop**:

    - Descarga e instala [Docker Desktop para Windows](https://docs.docker.com/desktop/install/windows-install/).
    - Activa el backend **WSL 2** durante la instalación para obtener el mejor rendimiento.

---

## 🚀 Instalación paso a paso

### 📁 1. Crea una carpeta para el proyecto

Abre una terminal, ve a la carpeta donde quieras guardar LibreFolio (por ejemplo, tu carpeta de Documentos) y después crea una carpeta `librefolio` y entra en ella:

```bash
# 🏠 Go to the main folder where you want to place the project (e.g. Documents)
cd /path/to/your/folder

# 📁 Create and enter the LibreFolio folder
mkdir librefolio
cd librefolio
```

### 📥 2. Obtén los archivos de configuración base

LibreFolio necesita dos archivos: `docker-compose.yml`, que describe el contenedor, y `.env`, que contiene tu configuración. Descarga ambos desde el repositorio oficial con uno de estos comandos:

=== "wget"

    ```bash
    # 📥 Download the official docker-compose.yml file
    wget https://raw.githubusercontent.com/Librefolio/LibreFolio/main/docker-compose.prod.yml -O docker-compose.yml

    # 🔑 Download the .env.example file and save it as .env
    wget https://raw.githubusercontent.com/Librefolio/LibreFolio/main/.env.example -O .env
    ```

=== "curl"

    ```bash
    # 📥 Download the official docker-compose.yml file
    curl -L https://raw.githubusercontent.com/Librefolio/LibreFolio/main/docker-compose.prod.yml -o docker-compose.yml

    # 🔑 Download the .env.example file and save it as .env
    curl -L https://raw.githubusercontent.com/Librefolio/LibreFolio/main/.env.example -o .env
    ```

El stack ejecuta la imagen oficial del GitHub Container Registry (GHCR) y guarda todos tus datos en una carpeta `LibreFolio-data` junto a `docker-compose.yml`.

??? example "✍️ ¿Prefieres escribir `docker-compose.yml` a mano?"

    Crea un archivo llamado `docker-compose.yml` y pega este contenido, el mismo servicio que el archivo oficial:

    ```yaml
    services:
      librefolio:
        image: ${LIBREFOLIO_IMAGE:-ghcr.io/librefolio/librefolio:latest}
        container_name: librefolio
        restart: unless-stopped
        ports:
          - "${PORT:-6040}:6040"
        volumes:
          - ./LibreFolio-data:/app/backend/data/prod-docker
        env_file: .env
        environment:
          - LIBREFOLIO_DATA_DIR=/app/backend/data/prod-docker
          - HOST=0.0.0.0
          - PORT=6040
        healthcheck:
          test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:6040/api/v1/system/health')"]
          interval: 30s
          timeout: 10s
          start_period: 15s
          retries: 3
    ```

    La línea `env_file: .env` necesita un archivo `.env` en la misma carpeta: descárgalo como se muestra arriba o crea uno vacío; de lo contrario, Docker se detiene con un error.

### ▶️ 3. Inicia la aplicación

Inicia LibreFolio en segundo plano:

```bash
docker compose up -d
```

Docker descarga la imagen oficial de GHCR e inicia LibreFolio. La etiqueta `latest` es la [variante ligera](#image-variants-full-and-light) de la imagen, la opción predeterminada recomendada.

### 🌐 4. Accede a LibreFolio

Abre tu navegador en **`http://localhost:6040`**.

En tu primera visita, LibreFolio muestra la página de inicio de sesión: haz clic en **Regístrate aquí** para crear tu cuenta. La primera cuenta se convierte automáticamente en el **administrador**; para dar acceso a otras personas, envíales un [enlace de invitación](../admin/users/invitations.md#invitations).

??? tip "🖥️ Consulta el estado y los registros (opcional)"

    Desde la terminal, `docker compose logs -f` sigue los registros de LibreFolio (`Ctrl+C` deja de seguirlos). Para una vista gráfica de tus contenedores y sus registros en tiempo real, prueba **[Portainer](https://github.com/portainer/portainer)**, una herramienta de gestión de Docker ligera y muy utilizada.

### 📶 5. Acceso a la red local y remota

Una vez iniciado, se puede acceder a LibreFolio:

- 💻 desde el **equipo anfitrión**, en `http://localhost:6040`;
- 📱 desde **otros dispositivos de la misma red local** (smartphones, tabletas, otros PC), en la dirección IP local del equipo anfitrión, por ejemplo `http://192.168.1.100:6040`.

??? note "🛡️ Cortafuegos — solo si otros dispositivos no pueden conectarse"

    Abre el puerto `6040` en el cortafuegos del equipo anfitrión:

    === "Debian / Ubuntu (UFW)"

        ```bash
        sudo ufw allow 6040/tcp
        ```

    === "RHEL / Rocky Linux / Fedora (Firewalld)"

        ```bash
        sudo firewall-cmd --add-port=6040/tcp --permanent
        sudo firewall-cmd --reload
        ```

🌍 **Fuera de casa**, usa la solución que prefieras, como un proxy inverso con un certificado SSL. Para la configuración más sencilla y segura, sin abrir puertos en el router, **recomendamos Tailscale**: consulta [Exposición con Tailscale](../admin/service_exposure.md).

---

## 🏷️ Variantes de la imagen: completa y ligera {: #image-variants-full-and-light }

La imagen oficial está disponible en dos variantes. Ambas contienen toda la aplicación y todas las páginas de texto de la documentación, en los cuatro idiomas; solo difieren en las capturas de pantalla de la documentación:

- 🪶 **Ligera** (la opción predeterminada recomendada): **sin las capturas de pantalla de la documentación**, que se cargan bajo demanda desde el sitio de documentación en línea. Unos 450 MB de descarga.
- 🗂️ **Completa**: incluye también las capturas de pantalla de la documentación (escritorio y móvil, en los cuatro idiomas, en temas claro y oscuro), de modo que la documentación integrada funciona totalmente sin conexión. Una descarga más grande.

Cada versión se publica con estas etiquetas:

| Etiqueta | Variante | Úsala para |
|-----|---------|-----------|
| <span class="lf-recommended"></span>`latest` | 🪶 Ligera | Seguir la versión más reciente (la etiqueta que usa el `docker-compose.yml` de arriba) |
| `X.Y.Z` (p. ej. `1.1.0`) | 🗂️ Completa | Fijar una versión, con la documentación totalmente sin conexión |
| `X.Y.Z-light` (p. ej. `1.1.0-light`) | 🪶 Ligera | Fijar una versión y permanecer en la variante ligera |

- Las etiquetas de versión no llevan `v`: `1.1.0`, no `v1.1.0` como en la página de versiones de GitHub.
- No existe la etiqueta `latest-light`: `latest` ya es la variante ligera.
- La variante completa solo existe con un número de versión. Usarla implica fijar una versión, y una imagen fijada no pasa por sí sola a versiones más recientes (consulta [Actualizar LibreFolio](#updating)).

!!! warning "La variante ligera necesita internet para las capturas de pantalla de la documentación"

    Con la variante ligera (`latest` o cualquier etiqueta `-light`), ver las capturas de pantalla dentro de la documentación integrada (menú Ayuda) requiere una **conexión a internet**, porque se obtienen del sitio de documentación en línea. Todo lo demás —toda la aplicación y todo el texto de la documentación— se sirve desde la propia imagen.

??? example "🗂️ Cambiar a la variante completa"

    Añade esta línea a tu archivo `.env`, con la versión que quieras:

    ```bash
    LIBREFOLIO_IMAGE=ghcr.io/librefolio/librefolio:1.1.0
    ```

    Después ejecuta `docker compose up -d`: Docker descarga esa imagen y reinicia LibreFolio con ella. Si tu `docker-compose.yml` tiene una línea `image:` fija, sin `LIBREFOLIO_IMAGE`, pon la etiqueta en esa línea en su lugar.

---

## 🧠 Memoria {: #memory }

LibreFolio no necesita un límite de memoria: Docker no pone ninguno si no lo pides, y el archivo Compose tampoco, así que el servidor usa la que necesita.

**Si pones un límite, que sea de al menos 2 GB.** Medidas en Docker, con datos inventados:

| Qué está haciendo LibreFolio | Memoria |
| --- | --- |
| Nada: está esperando | unos 260 MB |
| Una [Exportación IA](ai-export/index.md) de 40 activos | unos 900 MB con un solo núcleo de procesador, 1,1 GB con cuatro o más |
| Un plan grande del [Reequilibrador](tools/portfolio-rebalancer/index.md): 40 activos, 5 brókeres | alrededor de 1 GB |

Un solo trabajo así puede llenar 1 GB, y dos a la vez pueden necesitar más: Docker puede entonces detener el servidor.

Para poner un límite, añade esta línea al servicio `librefolio` en `docker-compose.yml` y ejecuta `docker compose up -d`:

```yaml
services:
  librefolio:
    mem_limit: 2g  # opcional: sin esta línea no hay ningún límite
```

---

## ⚙️ Opciones de configuración

Toda la configuración de LibreFolio, como el puerto y la clave de seguridad de la sesión, se encuentra en el archivo `.env` como variables de entorno.

Para conocer cada opción y cómo se resuelve su valor, consulta la [Guía de configuración del Manual del administrador](../admin/configuration/index.md).

---

## 💾 Copia de seguridad de los datos {#data-backup}

Todos tus datos (la base de datos SQLite, los archivos subidos, los informes de los brókeres y los registros) se encuentran en la carpeta `./LibreFolio-data`, junto a `docker-compose.yml`. Haz una copia de seguridad de esa carpeta, deteniendo antes el contenedor para obtener una copia consistente.

Para saber qué guardar y cómo hacerlo, consulta la [sección de copia de seguridad del Manual del administrador](../admin/filesystem.md#backup).

---

## 🔄 Actualizar LibreFolio {#updating}

Las migraciones de la base de datos se ejecutan automáticamente cuando se inicia el contenedor y están diseñadas para conservar los datos existentes, mientras que lo que calcula una función, como la simulación de riesgo **What if…?**, puede cambiar entre versiones: los cambios de cada versión se enumeran después de la actualización (ver más abajo), y la página de la simulación describe [cuánto historial lee](../financial-theory/technical-analysis/risk-metrics/simulation-modes/index.md#why-beta). Haz una [copia de seguridad](#data-backup) antes de actualizar: es tu forma de volver atrás si algo sale mal.

- Con la etiqueta `latest` siempre obtienes la versión más reciente, junto con cualquier cambio que traiga.
- Para actualizar solo cuando tú decidas, fija una versión en lugar de `latest`: `ghcr.io/librefolio/librefolio:1.1.0` (variante completa) o `ghcr.io/librefolio/librefolio:1.1.0-light` (variante ligera). Consulta [Variantes de la imagen](#image-variants-full-and-light).
- Después de la actualización, cada usuario ve una vez qué ha cambiado desde la última versión que utilizó: consulta [Novedades tras una actualización](settings/about/changelog.md#whats-new).

### 🛠️ 1. Actualización manual {: #manual-update }

Para actualizar LibreFolio a la imagen más reciente:

```bash
# 🛑 Stop the running container
docker compose down

# 📥 Download the newest version of the image from the registry
docker compose pull

# 🚀 Restart LibreFolio using the new image
docker compose up -d
```

Las migraciones de la base de datos se ejecutan por sí solas al iniciar el contenedor.

??? warning "🧯 LibreFolio no vuelve a arrancar tras una actualización"

    Si falla una migración de la base de datos, LibreFolio se detiene y su registro (`docker compose logs librefolio`) muestra `Failed to apply database migrations` con el error; Docker entonces reinicia el contenedor continuamente. Detenlo con `docker compose down`, restaura tu [copia de seguridad](#data-backup) de `LibreFolio-data` y fija la versión que estabas usando hasta que se resuelva el problema.

### 🤖 2. Actualización automática (Watchtower)

**Watchtower** actualiza los contenedores en cuanto se publica una nueva imagen. Recomendamos su fork activo y actualizado, [nicholas-fedor/watchtower](https://github.com/nicholas-fedor/watchtower). De forma predeterminada vigila **todos** los contenedores en ejecución del sistema: este comando lo limita a LibreFolio y comprueba una vez a la semana, los domingos a las 04:00:

```bash
docker run -d \
  --name watchtower \
  -v /var/run/docker.sock:/var/run/docker.sock \
  -e TZ=Europe/Rome \
  nickfedor/watchtower \
  --cleanup \
  --schedule "0 0 4 * * 0" \
  librefolio
```

- `--schedule` acepta una expresión cron de seis campos, con los segundos primero; ajusta `TZ` a tu zona horaria.
- `--cleanup` elimina las imágenes antiguas para ahorrar espacio.
- Para cualquier otra opción, consulta el [repositorio del proyecto](https://github.com/nicholas-fedor/watchtower).

### 🔌 3. Otras alternativas de gestión

Para tener más control sobre las notificaciones y sobre cuándo actualizar:

- **[WUD (What's Up Docker)](https://github.com/getwud/wud)**: una herramienta de homelab con una cómoda **interfaz web** y notificaciones por Telegram, Discord, Gotify y más. Puede avisarte de nuevas versiones sin actualizar, dejando en tus manos la decisión de cuándo hacerlo.
- **[Diun (Docker Image Update Notifier)](https://github.com/crazy-max/diun)**: un notificador ligero que no necesita acceso de escritura al socket de Docker. Vigila los registros de imágenes en modo de solo lectura y te avisa cuando se publica una nueva versión de LibreFolio.
