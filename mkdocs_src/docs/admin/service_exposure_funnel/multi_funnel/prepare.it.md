# 📁 1. Prepara la cartella e lo script {: #step-1-prepare-the-folder-and-the-script }

**Dove: sul server, in un terminale.** Crea una cartella, ad esempio dove tieni i volumi persistenti di Docker:

```bash
# Create a folder for the Tailscale nodes and enter it
mkdir -p <path_chosen>/tailscale-nodes
cd <path_chosen>/tailscale-nodes
```

Scarica al suo interno lo script di avvio <a href="https://raw.githubusercontent.com/Librefolio/LibreFolio/main/mkdocs_src/docs/static/tailscale-guide/custom_startup.sh" target="_blank" rel="noopener noreferrer">custom_startup.sh</a>:

```bash
# Download the script from the official repository
wget https://raw.githubusercontent.com/Librefolio/LibreFolio/main/mkdocs_src/docs/static/tailscale-guide/custom_startup.sh
# Make the script executable
chmod +x custom_startup.sh
```

Risultato: la cartella `<path_chosen>/tailscale-nodes` contiene `custom_startup.sh` eseguibile; nel [passaggio 2](compose.md#step-2-configure-docker-compose) la monti nel container.

??? info "🔄 Hai già configurato il sidecar? Aggiorna la copia dello script"

    Lo script attuale funziona anche come **watchdog** e ha un health check Docker ([passaggio 2](compose.md#step-2-configure-docker-compose)). Se il tuo sidecar esegue una copia precedente:

    1. **Sul server, nella cartella dello script**: scarica di nuovo lo script. `-O custom_startup.sh` sovrascrive il file vecchio (senza, `wget` salva il download come `custom_startup.sh.1`).

        ```bash
        cd <path_chosen>/tailscale-nodes
        wget -O custom_startup.sh https://raw.githubusercontent.com/Librefolio/LibreFolio/main/mkdocs_src/docs/static/tailscale-guide/custom_startup.sh
        chmod +x custom_startup.sh
        ```

    2. **Nel tuo `docker-compose.yml`**: aggiungi al servizio Tailscale `TS_ENABLE_HEALTH_CHECK`, `TS_LOCAL_ADDR_PORT` e, facoltativamente, `STARTUP_TIMEOUT`, insieme al blocco `healthcheck`, esattamente come nel Passaggio 2.

    3. **Nella cartella del `docker-compose.yml`**: ricrea il container, un riavvio non applica le modifiche al compose.

        ```bash
        docker compose up -d
        ```

        Ricrea i servizi la cui configurazione è cambiata. In alternativa, l'azione *Ricrea* / ridistribuisci di Portainer o CasaOS.

    4. **Nel log del container**: `docker logs -f tailscale-librefolio` mostra `Tailscale is running.`, poi `Starting the funnel on port 6040...` e `Available on the internet:` con il tuo URL pubblico.

        Durante i 2 minuti di `start_period` dell'health check, Docker mostra il container **healthy** (`docker ps`, Portainer, CasaOS). Se continua a riavviarsi: pannello di risoluzione dei problemi nel [Passaggio 3](start.md#3-startup-and-approval).

<nav class="lf-step-nav" markdown>
[← Livello 4: Multi-Funnel con sidecar Docker](index.md){ .lf-step-nav__prev }
[2. Configura Docker Compose →](compose.md){ .lf-step-nav__next }
</nav>
