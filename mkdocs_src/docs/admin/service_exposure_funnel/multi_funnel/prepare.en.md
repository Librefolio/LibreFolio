# 📁 1. Prepare the Folder and the Script {: #step-1-prepare-the-folder-and-the-script }

**Where: on the server, in a terminal.** Create a folder, for example where you keep your Docker persistent volumes:

```bash
# Create a folder for the Tailscale nodes and enter it
mkdir -p <path_chosen>/tailscale-nodes
cd <path_chosen>/tailscale-nodes
```

Download the startup script <a href="https://raw.githubusercontent.com/Librefolio/LibreFolio/main/mkdocs_src/docs/static/tailscale-guide/custom_startup.sh" target="_blank" rel="noopener noreferrer">custom_startup.sh</a> into it:

```bash
# Download the script from the official repository
wget https://raw.githubusercontent.com/Librefolio/LibreFolio/main/mkdocs_src/docs/static/tailscale-guide/custom_startup.sh
# Make the script executable
chmod +x custom_startup.sh
```

Result: the folder `<path_chosen>/tailscale-nodes` holds an executable `custom_startup.sh`; in [step 2](compose.md#step-2-configure-docker-compose) you mount it in the container.

??? info "🔄 Set up the sidecar before? Update your copy of the script"

    The current script also works as a **watchdog** and has a Docker health check ([step 2](compose.md#step-2-configure-docker-compose)). If your sidecar runs an older copy:

    1. **On the server, in the script's folder**: download the script again. `-O custom_startup.sh` overwrites the old file (without it, `wget` saves the download as `custom_startup.sh.1`).

        ```bash
        cd <path_chosen>/tailscale-nodes
        wget -O custom_startup.sh https://raw.githubusercontent.com/Librefolio/LibreFolio/main/mkdocs_src/docs/static/tailscale-guide/custom_startup.sh
        chmod +x custom_startup.sh
        ```

    2. **In your `docker-compose.yml`**: add `TS_ENABLE_HEALTH_CHECK`, `TS_LOCAL_ADDR_PORT` and, optionally, `STARTUP_TIMEOUT` to the Tailscale service, together with the `healthcheck` block, exactly as in Step 2.

    3. **In the folder of the `docker-compose.yml`**: recreate the container, a restart does not apply compose changes.

        ```bash
        docker compose up -d
        ```

        It recreates the services whose configuration changed. Alternatively, the *Recreate* / re-deploy action of Portainer or CasaOS.

    4. **In the container log**: `docker logs -f tailscale-librefolio` shows `Tailscale is running.`, then `Starting the funnel on port 6040...` and `Available on the internet:` with your public URL.

        Within the 2-minute `start_period` of the health check, Docker shows the container as **healthy** (`docker ps`, Portainer, CasaOS). If it keeps restarting: troubleshooting panel in [Step 3](start.md#3-startup-and-approval).

<nav class="lf-step-nav" markdown>
[← Level 4: Multi-Funnel with Docker Sidecars](index.md){ .lf-step-nav__prev }
[2. Configure Docker Compose →](compose.md){ .lf-step-nav__next }
</nav>
