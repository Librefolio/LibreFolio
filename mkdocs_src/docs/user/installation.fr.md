# 🐳 Installation avec Docker (Utilisateur)

<div class="lf-cloud-offer" hidden data-search-exclude markdown>

!!! tip "Ce guide sert à installer LibreFolio vous-même"

    C’est gratuit et complet, et vos données restent sur votre ordinateur. Il faut un peu de pratique avec Docker et le terminal ; les mises à jour et les sauvegardes sont à votre charge.

    **Vous préférez ne pas vous en occuper ?** LibreFolio Cloud est fait pour ça : la même appli, mais l’installation, les mises à jour et les sauvegardes, c’est nous qui nous en occupons.

    [Je veux en savoir plus](https://librefolio.eu/?da=guida){ .md-button .md-button--primary }

</div>

Ce guide explique comment installer LibreFolio avec l'image Docker officielle préconstruite : la façon la plus simple et recommandée de l'exécuter à la maison.

Vous n'avez besoin que de Docker : pas de Python, Node.js ni Pipenv, et rien à compiler.

🍓 L'image officielle est publiée pour `amd64` et `arm64` : elle s'exécute donc nativement, sans émulation, sur un Raspberry Pi 4/5 (OS 64 bits) et sur les Mac Apple Silicon (les images ARM 32 bits ne sont pas publiées).

---

## ✅ Prérequis

Installez **Docker**, qui inclut Docker Compose, sur l'ordinateur qui exécutera LibreFolio :

=== "Linux"

    Suivez le guide officiel de Docker pour votre distribution : [Install Docker Engine](https://docs.docker.com/engine/install/). Sur Debian et Ubuntu, le guide ajoute d'abord le dépôt de paquets Docker, puis installe :

    ```bash
    sudo apt-get update
    sudo apt-get install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
    ```

    !!! warning "Permissions du groupe Docker (Linux)"

        Sous Linux, votre utilisateur système doit appartenir au groupe `docker` pour exécuter des commandes sans `sudo` :

        ```bash
        sudo usermod -aG docker $USER
        ```

        Puis **déconnectez-vous et reconnectez-vous** (ou exécutez `newgrp docker`) pour appliquer les modifications à votre session de terminal actuelle.

=== "macOS"

    Installez **Docker Desktop** :

    - [Télécharger Docker Desktop pour Mac](https://docs.docker.com/desktop/install/mac-install/) (Apple Silicon ou Intel).
    - Ou, avec Homebrew :

      ```bash
      brew install --cask docker-desktop
      ```

=== "Windows"

    Installez **Docker Desktop** :

    - Téléchargez et installez [Docker Desktop pour Windows](https://docs.docker.com/desktop/install/windows-install/).
    - Activez le backend **WSL 2** lors de l'installation pour de meilleures performances.

---

## 🚀 Installation étape par étape

### 📁 1. Créer un dossier de projet

Ouvrez un terminal, rendez-vous dans le dossier où vous souhaitez conserver LibreFolio (par exemple votre dossier Documents), puis créez un dossier `librefolio` et entrez-y :

```bash
# 🏠 Go to the main folder where you want to place the project (e.g. Documents)
cd /path/to/your/folder

# 📁 Create and enter the LibreFolio folder
mkdir librefolio
cd librefolio
```

### 📥 2. Obtenir les fichiers de configuration de base

LibreFolio a besoin de deux fichiers : `docker-compose.yml`, qui décrit le conteneur, et `.env`, qui contient vos paramètres. Téléchargez les deux depuis le dépôt officiel avec l'une de ces commandes :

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

La stack exécute l'image officielle depuis le GitHub Container Registry (GHCR) et conserve toutes vos données dans un dossier `LibreFolio-data` à côté de `docker-compose.yml`.

??? example "✍️ Vous préférez écrire `docker-compose.yml` à la main ?"

    Créez un fichier nommé `docker-compose.yml` et collez ce contenu, le même service que dans le fichier officiel :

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

    La ligne `env_file: .env` nécessite un fichier `.env` dans le même dossier : téléchargez-le comme indiqué ci-dessus, ou créez-en un vide, sinon Docker s'arrête avec une erreur.

### ▶️ 3. Démarrer l'application

Démarrez LibreFolio en arrière-plan :

```bash
docker compose up -d
```

Docker télécharge l'image officielle depuis GHCR et démarre LibreFolio. Le tag `latest` correspond à la [variante légère](#image-variants-full-and-light) de l'image, le choix par défaut recommandé.

### 🌐 4. Accéder à LibreFolio

Ouvrez votre navigateur à l'adresse **`http://localhost:6040`**.

Lors de votre première visite, LibreFolio affiche la page de connexion : cliquez sur **S'inscrire ici** pour créer votre compte. Le premier compte devient automatiquement **administrateur** ; pour permettre à d'autres personnes d'accéder, envoyez-leur un [lien d'invitation](../admin/users/invitations.md#invitations).

??? tip "🖥️ Surveiller l'état et les journaux (facultatif)"

    Depuis le terminal, `docker compose logs -f` suit les journaux de LibreFolio (`Ctrl+C` arrête le suivi). Pour une vue graphique de vos conteneurs et de leurs journaux en temps réel, essayez **[Portainer](https://github.com/portainer/portainer)**, un outil de gestion Docker léger et largement utilisé.

### 📶 5. Accès réseau local et distant

Une fois démarré, LibreFolio est accessible :

- 💻 depuis l'**ordinateur hôte**, à l'adresse `http://localhost:6040` ;
- 📱 depuis **d'autres appareils du même réseau local** (smartphones, tablettes, autres PC), à l'adresse IP locale de l'ordinateur hôte, par exemple `http://192.168.1.100:6040`.

??? note "🛡️ Pare-feu — uniquement si les autres appareils ne peuvent pas se connecter"

    Ouvrez le port `6040` dans le pare-feu de l'ordinateur hôte :

    === "Debian / Ubuntu (UFW)"

        ```bash
        sudo ufw allow 6040/tcp
        ```

    === "RHEL / Rocky Linux / Fedora (Firewalld)"

        ```bash
        sudo firewall-cmd --add-port=6040/tcp --permanent
        sudo firewall-cmd --reload
        ```

🌍 **Loin de chez vous**, utilisez la solution que vous préférez, comme un reverse proxy avec un certificat SSL. Pour la configuration la plus simple et la plus sûre, sans aucun port ouvert sur votre routeur, **nous recommandons Tailscale** : voir [Exposition avec Tailscale](../admin/service_exposure.md).

---

## 🏷️ Variantes de l'image : complète et légère {: #image-variants-full-and-light }

L'image officielle existe en deux variantes. Toutes deux contiennent l'application entière et toutes les pages textuelles de la documentation, dans les quatre langues ; elles ne diffèrent que par les captures d'écran de la documentation :

- 🪶 **Légère** (la valeur par défaut recommandée) : **sans les captures d'écran de la documentation**, qui se chargent à la demande depuis le site de documentation en ligne. Environ 450 Mo à télécharger.
- 🗂️ **Complète** : inclut également les captures d'écran de la documentation (bureau et mobile, dans les quatre langues, en thèmes clair et sombre), afin que la documentation intégrée fonctionne entièrement hors ligne. Un téléchargement plus volumineux.

Chaque version est publiée avec ces tags :

| Tag | Variante | À utiliser pour |
|-----|---------|-----------|
| <span class="lf-recommended"></span>`latest` | 🪶 Légère | Suivre la version la plus récente (le tag utilisé par le `docker-compose.yml` ci-dessus) |
| `X.Y.Z` (par ex. `1.1.0`) | 🗂️ Complète | Épingler une version, avec la documentation entièrement hors ligne |
| `X.Y.Z-light` (par ex. `1.1.0-light`) | 🪶 Légère | Épingler une version et rester sur la variante légère |

- Les tags de version n'ont pas de `v` : `1.1.0`, pas `v1.1.0` comme sur la page des versions publiées sur GitHub.
- Il n'existe pas de tag `latest-light` : `latest` est déjà la variante légère.
- La variante complète n'existe que sous un numéro de version. L'utiliser signifie épingler une version, et une image épinglée ne passe pas d'elle-même aux versions plus récentes (voir [Mise à jour de LibreFolio](#updating)).

!!! warning "La variante légère nécessite Internet pour les captures d'écran de la documentation"

    Avec la variante légère (`latest` ou tout tag `-light`), consulter les captures d'écran dans la documentation intégrée (menu Aide) nécessite une **connexion Internet**, car elles sont récupérées depuis le site de documentation en ligne. Tout le reste — l'application entière et tout le texte de la documentation — est servi depuis l'image elle-même.

??? example "🗂️ Passer à la variante complète"

    Ajoutez cette ligne à votre fichier `.env`, avec la version souhaitée :

    ```bash
    LIBREFOLIO_IMAGE=ghcr.io/librefolio/librefolio:1.1.0
    ```

    Exécutez ensuite `docker compose up -d` : Docker télécharge cette image et redémarre LibreFolio dessus. Si votre `docker-compose.yml` a une ligne `image:` fixe, sans `LIBREFOLIO_IMAGE`, mettez plutôt le tag sur cette ligne.

---

## 🧠 Mémoire {: #memory }

LibreFolio n'a pas besoin d'une limite de mémoire : Docker n'en met aucune si vous ne la demandez pas, le fichier Compose non plus, et le serveur prend donc ce qu'il lui faut.

**Si vous fixez une limite, qu'elle soit d'au moins 2 Go.** Mesures dans Docker, avec des données inventées :

| Ce que fait LibreFolio | Mémoire |
| --- | --- |
| Rien : il attend | environ 260 Mo |
| Un [Export IA](ai-export/index.md) de 40 actifs | environ 900 Mo avec un seul cœur de processeur, 1,1 Go avec quatre ou plus |
| Un grand plan du [Rééquilibreur](tools/portfolio-rebalancer/index.md) : 40 actifs, 5 courtiers | environ 1 Go |

Un seul travail de ce genre peut remplir 1 Go, et deux à la fois peuvent en demander plus : Docker peut alors arrêter le serveur.

Pour fixer une limite, ajoutez cette ligne au service `librefolio` dans `docker-compose.yml`, puis exécutez `docker compose up -d` :

```yaml
services:
  librefolio:
    mem_limit: 2g  # facultatif : sans cette ligne, il n'y a aucune limite
```

---

## ⚙️ Options de configuration

Tous les paramètres de LibreFolio, comme le port et la clé de sécurité de session, se trouvent dans le fichier `.env` sous forme de variables d'environnement.

Pour chaque option et la manière dont sa valeur est déterminée, voir le [Guide de configuration du manuel d'administration](../admin/configuration/index.md).

---

## 💾 Sauvegarde des données {#data-backup}

Toutes vos données (la base de données SQLite, les fichiers téléversés, les rapports de courtier et les journaux) se trouvent dans le dossier `./LibreFolio-data` à côté de `docker-compose.yml`. Sauvegardez ce dossier, en arrêtant d'abord le conteneur pour obtenir une copie cohérente.

Pour savoir quoi sauvegarder et comment, voir la [section Sauvegarde du manuel d'administration](../admin/filesystem.md#backup).

---

## 🔄 Mise à jour de LibreFolio {#updating}

Les migrations de base de données s'exécutent automatiquement au démarrage du conteneur et sont conçues pour conserver les données existantes, tandis que ce qu'une fonctionnalité calcule, comme la simulation de risque **Et si… ?**, peut changer entre les versions : les changements apportés par chaque version sont listés après la mise à jour (voir ci-dessous), et la page de la simulation décrit [combien d'historique elle lit](../financial-theory/technical-analysis/risk-metrics/simulation-modes/index.md#why-beta). Faites une [sauvegarde](#data-backup) avant de mettre à jour : c'est votre moyen de revenir en arrière si quelque chose se passe mal.

- Avec le tag `latest`, vous obtenez toujours la version la plus récente, avec tous les changements qu'elle apporte.
- Pour ne mettre à jour que lorsque vous le décidez, épinglez une version au lieu de `latest` : `ghcr.io/librefolio/librefolio:1.1.0` (variante complète) ou `ghcr.io/librefolio/librefolio:1.1.0-light` (variante légère). Voir [Variantes de l'image](#image-variants-full-and-light).
- Après la mise à jour, chaque utilisateur voit une seule fois ce qui a changé depuis la dernière version qu'il a utilisée : voir [Nouveautés après une mise à jour](settings/about/changelog.md#whats-new).

### 🛠️ 1. Mise à jour manuelle {: #manual-update }

Pour mettre à jour LibreFolio vers l'image la plus récente :

```bash
# 🛑 Stop the running container
docker compose down

# 📥 Download the newest version of the image from the registry
docker compose pull

# 🚀 Restart LibreFolio using the new image
docker compose up -d
```

Les migrations de base de données s'exécutent d'elles-mêmes au démarrage du conteneur.

??? warning "🧯 LibreFolio ne revient pas après une mise à jour"

    Si une migration de base de données échoue, LibreFolio s'arrête et son journal (`docker compose logs librefolio`) affiche `Failed to apply database migrations` avec l'erreur ; Docker continue alors de redémarrer le conteneur. Arrêtez-le avec `docker compose down`, restaurez votre [sauvegarde](#data-backup) de `LibreFolio-data`, et épinglez la version que vous utilisiez jusqu'à ce que le problème soit résolu.

### 🤖 2. Mise à jour automatique (Watchtower)

**Watchtower** met à jour les conteneurs dès qu'une nouvelle image est publiée. Nous recommandons son fork actif et à jour, [nicholas-fedor/watchtower](https://github.com/nicholas-fedor/watchtower). Par défaut, il surveille **tous** les conteneurs en cours d'exécution sur le système. Cette commande le limite à LibreFolio et vérifie une fois par semaine, le dimanche à 04:00 :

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

- `--schedule` prend une expression cron à six champs, les secondes en premier ; réglez `TZ` sur votre fuseau horaire.
- `--cleanup` supprime les anciennes images pour économiser de l'espace.
- Pour toutes les autres options, voir le [dépôt du projet](https://github.com/nicholas-fedor/watchtower).

### 🔌 3. Autres alternatives de gestion

Pour plus de contrôle sur les notifications et sur le moment de la mise à jour :

- **[WUD (What's Up Docker)](https://github.com/getwud/wud)** : un outil pour homelab avec une **interface web** pratique et des notifications via Telegram, Discord, Gotify et plus encore. Il peut vous signaler la parution de nouvelles versions sans effectuer la mise à jour, vous laissant le choix du moment.
- **[Diun (Docker Image Update Notifier)](https://github.com/crazy-max/diun)** : un notificateur léger qui n'a pas besoin d'un accès en écriture au socket Docker. Il surveille les registres d'images en lecture seule et vous prévient lorsqu'une nouvelle version de LibreFolio est publiée.
