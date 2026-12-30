# 📄 Le fichier Compose : `docker-compose.yml` {: #docker-composeyml }

Il définit le service `librefolio` et son répertoire de données persistantes.

---

## 🔝 Priorité de résolution {: #resolution-priority }

De la plus faible à la plus élevée :

```mermaid
graph LR
    CodeDefaults[1. Valeurs par défaut du code] --> EnvFile[2. Fichier .env]
    HostShell[3. Variables d’environnement de l’hôte]
    DockerCompose[4. Bloc environment de docker-compose.yml]

    EnvFile --> HostShell
    HostShell --> DockerCompose
```

`.env` arrive dans le conteneur par `env_file` ; le bloc `environment:` l’emporte sur lui.
Pour les espaces réservés `${…}` du fichier Compose, comme `${PORT:-6040}`, une variable de votre shell l’emporte sur `.env`.

---

## 🔧 Service : `librefolio` {: #service-librefolio }

| Clé | Valeur | Bon à savoir |
| --- | --- | --- |
| 🏷️ `image` | `ghcr.io/librefolio/librefolio:latest` (fichier de production) ou votre `librefolio:latest` local (fichier du dépôt) | `LIBREFOLIO_IMAGE` dans `.env` choisit un autre tag |
| 🏗️ `build` | Fichier du dépôt uniquement : construit le `Dockerfile` à la racine | Arguments `UID`, `GID` et `DOCS_VARIANT` |
| 🔌 `ports` | hôte `${PORT:-6040}` → conteneur `6040` | `PORT` choisit le côté hôte ; dans le conteneur, le serveur écoute toujours sur `6040`, le seul port de l’image |
| 📂 `volumes` | bind mount `./LibreFolio-data` → `/app/backend/data/prod-docker` | |
| 📝 `env_file: .env` | Votre configuration (copiée depuis `.env.example`) | |
| 🌍 `environment` | `LIBREFOLIO_DATA_DIR` (chemin dans le conteneur), `HOST=0.0.0.0`, `PORT=6040` | Laissez-les tels quels. `PORT=6040` remplace le port hôte de votre `.env` : les commandes `dev.py` dans le conteneur ([`docker exec`](commands.md#docker-exec)) cherchent le serveur sur le bon port, et `db upgrade` le voit en cours d’exécution et refuse de démarrer |
| 🩺 `healthcheck` | `GET /api/v1/system/health` toutes les 30 secondes | Il indique seulement à Docker que le serveur répond |

---

## 💾 Répertoire de données : `LibreFolio-data/` {: #data-directory-librefolio-data }

**Bind mount** à côté du fichier Compose : base de données SQLite, fichiers téléversés personnalisés, rapports de courtiers, journaux.
Il survit à l’arrêt, au redémarrage et à la suppression du conteneur ; vous le sauvegardez directement depuis l’hôte.

Le dossier de travail des sauvegardes et le cache restent dans le `/tmp` du conteneur, sur le disque de Docker, et non en RAM : l'espace dont une sauvegarde a besoin est pris là ([Dossiers en dehors du répertoire de données](../filesystem.md#outside-folders)).

---

## 🎮 Personnaliser `docker-compose.yml` {: #1-customizing-docker-composeyml }

Le fichier Compose lit ces variables dans `.env` : modifiez-les là, pas dans le fichier. Après un changement, redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

### `PORT` {: #compose-port }

Le port de l’hôte qui atteint LibreFolio, par exemple `PORT=3000`. À l’intérieur du conteneur, le serveur écoute toujours sur `6040`.

**Valeur par défaut** : `6040`. Voir [`PORT`](../configuration/server.md#port).

### `LIBREFOLIO_IMAGE` {: #compose-image }

Le tag de l’image à exécuter, par exemple `LIBREFOLIO_IMAGE=ghcr.io/librefolio/librefolio:1.1.0`.

**Valeur par défaut** : `ghcr.io/librefolio/librefolio:latest` dans `docker-compose.prod.yml` ; `librefolio:latest`, construite par `./dev.py docker build`, dans le fichier du dépôt. Les tags : [Variantes de l’image](../../user/installation.md#image-variants-full-and-light).

### `UID`, `GID` {: #compose-uid-gid }

L’utilisateur et le groupe qui possèdent les fichiers de données, lus uniquement lorsque l’image est construite à partir du fichier du dépôt. Pour les faire correspondre à ceux de l’hôte : `./dev.py docker build` sous l’utilisateur qui doit posséder les fichiers, ou `UID=1001` et `GID=1001` dans `.env`, puis `docker compose build`.

**Valeur par défaut** : `1000`. Voir [Utilisateur et permissions](permissions.md#user-and-permissions).

### `DOCS_VARIANT` {: #compose-docs-variant }

`light` construit l’image sans les captures d’écran de cette documentation ; lue uniquement lorsque l’image est construite à partir du fichier du dépôt.

**Valeur par défaut** : `full`. Les deux variantes : [Variantes de l’image](../../user/installation.md#image-variants-full-and-light).

Trois changements ne sont pas des variables :

- 📂 **Le chemin des données** : le bind mount dans `docker-compose.yml`, par exemple `./my-data:/app/backend/data/prod-docker`.
- 📝 **Toute la configuration** : dans `.env`, copié depuis `.env.example` ([Variables d’environnement](#4-environment-variables)).
- 🧠 **Une limite de mémoire**, facultative : voir [Mémoire](../../user/installation.md#memory).

Le premier compte créé dans le navigateur devient l’administrateur : aucune commande. Pour que LibreFolio le crée au premier démarrage, à partir de `LIBREFOLIO_ADMIN_EMAIL` : [L’administrateur initial](../configuration_accounts/initial_admin.md#initial-admin).

??? example "📄 Le `docker-compose.yml` du dépôt, annoté"

    ```yaml
    services:
      librefolio:
        image: ${LIBREFOLIO_IMAGE:-librefolio:latest}  # Built by ./dev.py docker build
        build:
          context: .
          args:
            UID: ${UID:-1000}              # UID owning the data files (build time only)
            GID: ${GID:-1000}              # GID owning the data files (build time only)
            DOCS_VARIANT: ${DOCS_VARIANT:-full}  # light = no documentation screenshots
        container_name: librefolio
        # No 'user:' directive — entrypoint starts as root, fixes permissions,
        # then drops to the numeric LIBREFOLIO_UID:LIBREFOLIO_GID via gosu, like ./dev.py docker exec.
        restart: unless-stopped
        ports:
          - "${PORT:-6040}:6040"           # Production port — change via PORT in .env
        volumes:
          - ./LibreFolio-data:/app/backend/data/prod-docker  # Persistent data (bind mount)
        env_file: .env                     # All config from .env file
        environment:
          - LIBREFOLIO_DATA_DIR=/app/backend/data/prod-docker  # Docker-specific override
          - HOST=0.0.0.0
          - PORT=6040                      # The container's port; PORT in .env sets the host side
        healthcheck:
          test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:6040/api/v1/system/health')"]
          interval: 30s
          timeout: 10s
          start_period: 15s
          retries: 3
    ```

    `docker-compose.prod.yml` contient le même service sans `build:` ; son image par défaut est `ghcr.io/librefolio/librefolio:latest`.

---

## 🔑 Variables d’environnement {: #4-environment-variables }

Toute la configuration est **dans `.env`** (copié depuis `.env.example`) ; laissez les variables Docker du bloc `environment:` telles quelles. Chaque variable et son effet : [Guide de configuration](../configuration/index.md).

🔐 **Utilisateurs connectés d’un redémarrage à l’autre.** Dans `.env`, mettez `JWT_SECRET` à une longue chaîne aléatoire, par exemple la sortie de `openssl rand -hex 32` :

```bash
JWT_SECRET=<output of openssl rand -hex 32>
```

Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.
Sans cela, LibreFolio génère une nouvelle clé à chaque démarrage : chaque redémarrage ou mise à jour du conteneur déconnecte tout le monde.
