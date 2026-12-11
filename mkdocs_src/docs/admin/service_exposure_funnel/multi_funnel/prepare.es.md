# 📁 1. Preparar la carpeta y el script {: #step-1-prepare-the-folder-and-the-script }

**Dónde: en el servidor, en una terminal.** Crea una carpeta, por ejemplo donde guardas tus volúmenes persistentes de Docker:

```bash
# Create a folder for the Tailscale nodes and enter it
mkdir -p <path_chosen>/tailscale-nodes
cd <path_chosen>/tailscale-nodes
```

Descarga en ella el script de inicio <a href="https://raw.githubusercontent.com/Librefolio/LibreFolio/main/mkdocs_src/docs/static/tailscale-guide/custom_startup.sh" target="_blank" rel="noopener noreferrer">custom_startup.sh</a>:

```bash
# Download the script from the official repository
wget https://raw.githubusercontent.com/Librefolio/LibreFolio/main/mkdocs_src/docs/static/tailscale-guide/custom_startup.sh
# Make the script executable
chmod +x custom_startup.sh
```

Resultado: la carpeta `<path_chosen>/tailscale-nodes` contiene un `custom_startup.sh` ejecutable; en el [paso 2](compose.md#step-2-configure-docker-compose) lo montas en el contenedor.

??? info "🔄 ¿Ya configuraste el sidecar antes? Actualiza tu copia del script"

    El script actual también funciona como **watchdog** y tiene una comprobación de estado de Docker ([paso 2](compose.md#step-2-configure-docker-compose)). Si tu sidecar ejecuta una copia anterior:

    1. **En el servidor, en la carpeta del script**: descarga el script de nuevo. `-O custom_startup.sh` sobrescribe el archivo antiguo (sin esa opción, `wget` guarda la descarga como `custom_startup.sh.1`).

        ```bash
        cd <path_chosen>/tailscale-nodes
        wget -O custom_startup.sh https://raw.githubusercontent.com/Librefolio/LibreFolio/main/mkdocs_src/docs/static/tailscale-guide/custom_startup.sh
        chmod +x custom_startup.sh
        ```

    2. **En tu `docker-compose.yml`**: añade `TS_ENABLE_HEALTH_CHECK`, `TS_LOCAL_ADDR_PORT` y, opcionalmente, `STARTUP_TIMEOUT` al servicio de Tailscale, junto con el bloque `healthcheck`, exactamente como en el Paso 2.

    3. **En la carpeta del `docker-compose.yml`**: vuelve a crear el contenedor, un reinicio no aplica los cambios de compose.

        ```bash
        docker compose up -d
        ```

        Vuelve a crear los servicios cuya configuración cambió. Alternativamente, la acción *Recreate* / volver a desplegar de Portainer o CasaOS.

    4. **En el log del contenedor**: `docker logs -f tailscale-librefolio` muestra `Tailscale is running.`, luego `Starting the funnel on port 6040...` y `Available on the internet:` con tu URL pública.

        Dentro del `start_period` de 2 minutos de la comprobación de estado, Docker muestra el contenedor como **healthy** (`docker ps`, Portainer, CasaOS). Si se sigue reiniciando: panel de solución de problemas en el [Paso 3](start.md#3-startup-and-approval).

<nav class="lf-step-nav" markdown>
[← Nivel 4: Multi-Funnel con sidecars de Docker](index.md){ .lf-step-nav__prev }
[2. Configurar Docker Compose →](compose.md){ .lf-step-nav__next }
</nav>
