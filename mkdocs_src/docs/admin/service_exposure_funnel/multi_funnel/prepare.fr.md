# 📁 1. Préparer le dossier et le script {: #step-1-prepare-the-folder-and-the-script }

**Où : sur le serveur, dans un terminal.** Créez un dossier, par exemple là où vous conservez vos volumes persistants Docker :

```bash
# Create a folder for the Tailscale nodes and enter it
mkdir -p <path_chosen>/tailscale-nodes
cd <path_chosen>/tailscale-nodes
```

Téléchargez-y le script de démarrage <a href="https://raw.githubusercontent.com/Librefolio/LibreFolio/main/mkdocs_src/docs/static/tailscale-guide/custom_startup.sh" target="_blank" rel="noopener noreferrer">custom_startup.sh</a> :

```bash
# Download the script from the official repository
wget https://raw.githubusercontent.com/Librefolio/LibreFolio/main/mkdocs_src/docs/static/tailscale-guide/custom_startup.sh
# Make the script executable
chmod +x custom_startup.sh
```

Résultat : le dossier `<path_chosen>/tailscale-nodes` contient un `custom_startup.sh` exécutable ; à l’[étape 2](compose.md#step-2-configure-docker-compose), vous le montez dans le conteneur.

??? info "🔄 Sidecar configuré auparavant ? Mettez à jour votre copie du script"

    Le script actuel agit aussi comme un **watchdog** et dispose d’une vérification de santé Docker ([étape 2](compose.md#step-2-configure-docker-compose)). Si votre sidecar utilise une ancienne copie :

    1. **Sur le serveur, dans le dossier du script** : retéléchargez le script. `-O custom_startup.sh` écrase l’ancien fichier (sans lui, `wget` enregistre le téléchargement sous `custom_startup.sh.1`).

        ```bash
        cd <path_chosen>/tailscale-nodes
        wget -O custom_startup.sh https://raw.githubusercontent.com/Librefolio/LibreFolio/main/mkdocs_src/docs/static/tailscale-guide/custom_startup.sh
        chmod +x custom_startup.sh
        ```

    2. **Dans votre `docker-compose.yml`** : ajoutez `TS_ENABLE_HEALTH_CHECK`, `TS_LOCAL_ADDR_PORT` et, éventuellement, `STARTUP_TIMEOUT` au service Tailscale, ainsi que le bloc `healthcheck`, exactement comme à l’étape 2.

    3. **Dans le dossier du `docker-compose.yml`** : recréez le conteneur, un redémarrage n’applique pas les modifications du compose.

        ```bash
        docker compose up -d
        ```

        Cela recrée les services dont la configuration a changé. Autre possibilité : l’action *Recreate* / redéployer de Portainer ou CasaOS.

    4. **Dans le journal du conteneur** : `docker logs -f tailscale-librefolio` affiche `Tailscale is running.`, puis `Starting the funnel on port 6040...` et `Available on the internet:` avec votre URL publique.

        Pendant les 2 minutes du `start_period` de la vérification de santé, Docker affiche le conteneur comme **healthy** (`docker ps`, Portainer, CasaOS). S’il redémarre en boucle : panneau de dépannage de l’[étape 3](start.md#3-startup-and-approval).

<nav class="lf-step-nav" markdown>
[← Niveau 4 : Multi-Funnel avec sidecars Docker](index.md){ .lf-step-nav__prev }
[2. Configurer Docker Compose →](compose.md){ .lf-step-nav__next }
</nav>
