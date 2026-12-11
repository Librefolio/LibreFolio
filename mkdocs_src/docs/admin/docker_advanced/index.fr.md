# 🐳 Guide Docker avancé

Pour ceux qui personnalisent le déploiement Docker, construisent leur propre image ou font la maintenance du conteneur.
Pour une première installation, commencez par le [Guide d’installation](../../user/installation.md).

Deux fichiers Compose :

| Fichier | Image qu’il exécute |
| --- | --- |
| `docker-compose.prod.yml` | L’image officielle de GHCR. Le guide d’installation l’enregistre sous `docker-compose.yml`. |
| `docker-compose.yml`, dans le dépôt | Une image que vous construisez vous-même avec `./dev.py docker build`. |

Où se lancent les commandes de ces pages :

| Commande | Où |
| --- | --- |
| `docker compose …` | Sur l’hôte, dans le dossier qui contient `docker-compose.yml` et `.env`. Aucune copie du dépôt nécessaire. |
| `./dev.py docker …` | Sur l’hôte, à la racine d’une copie du dépôt. |
| `./dev.py docker exec <cmd>` | Depuis la copie du dépôt ; la commande s’exécute **dans le conteneur en cours d’exécution** ([détails](commands.md#docker-exec)). |
| `docker compose run --rm librefolio …` | Dans le dossier de `docker-compose.yml`, serveur arrêté : un conteneur ponctuel ([correctifs](post_migration.md#post-migration-fixes)). |

---

## 📚 Les pages de ce guide {: #pages }

- 📄 **[Le fichier Compose](compose.md)** — ce que définit `docker-compose.yml`, quelle valeur l’emporte, le répertoire de données, sa personnalisation, les variables d’environnement
- 👤 **[Utilisateur et permissions](permissions.md)** — qui possède les fichiers de `LibreFolio-data/`, et comment faire correspondre l’utilisateur de l’hôte
- 🛠️ **[Commandes Docker](commands.md)** — construire et exécuter l’image, `docker exec`, mode test
- 📈 **[Surveiller LibreFolio](monitoring.md)** — la vérification `/api/v1/system/ready` pour Uptime Kuma ou un orchestrateur
- 🩹 **[Correctifs post-migration](post_migration.md)** — les réparations à chaque démarrage, et comment les lancer serveur arrêté
- 💾 **[Sauvegarde de la base de données](database_backup.md)** — une copie cohérente de la base de données, avec ou sans arrêt
- ✅ **[Vérifier l’image que vous téléchargez](verify_image.md)** — contrôler qu’une image provient de la chaîne de LibreFolio

---

## ⚠️ Prérequis {: #prerequisites }

1. **Groupe Docker (Linux)**, pour utiliser Docker sans `sudo`. Sur l’hôte :

    ```bash
    sudo usermod -aG docker $USER
    ```

    Déconnectez-vous puis reconnectez-vous, ou exécutez `newgrp docker`. Sans cela, toutes les commandes `docker` et `docker compose` échouent avec une erreur de permission.

2. **Fichier `.env`**, à côté du fichier Compose. `./dev.py docker build` refuse de continuer sans lui. Dans une copie du dépôt :

    ```bash
    cp .env.example .env
    $EDITOR .env          # review and customize parameters
    ```

---

## 🏗️ Architecture {: #architecture }

L’image est **destinée uniquement à l’exécution** : l’application web (SvelteKit) et la documentation (MkDocs) sont construites sur l’hôte puis copiées dedans ; `./dev.py docker build` le fait pour vous.
Étapes de construction, contenu et démarrage : [Vue d’ensemble de l’architecture → Image Docker](../../developer/architecture/overview/docker.md#docker-image).

---

## 🏭 Considérations pour la production {: #production-considerations }

Avant d’utiliser LibreFolio pour de bon : [personnalisez le fichier Compose](compose.md#1-customizing-docker-composeyml), définissez les [variables d’environnement](compose.md#4-environment-variables), prévoyez la [sauvegarde de la base de données](database_backup.md) et [vérifiez l’image](verify_image.md). Exposez-le ensuite :

### 🔒 Sécurité et exposition (Tailscale et proxy inverse) {: #2-security-and-exposure-tailscale-and-reverse-proxy }

| Voie | Quand | Guide |
| --- | --- | --- |
| <span class="lf-recommended"></span>**Tailscale** (recommandé, le plus simple) | HTTPS automatique, sans ports de routeur ni DNS public | [Guide d’exposition avec Tailscale](../service_exposure.md) |
| **Proxy inverse classique** (Nginx, Traefik) | Vous avez déjà une infrastructure web, vos propres certificats SSL/TLS, plusieurs applications sur un serveur, des en-têtes de sécurité personnalisés ou une limitation de débit | Ci-dessous |

Une fois exposé, [Vérifier la sécurité de la connexion](../connection_checks.md) montre comment contrôler que les utilisateurs se connectent de façon sécurisée et, [derrière un proxy inverse](../connection_proxy/index.md#reverse-proxy), que le cookie de session est `Secure`.

Derrière un proxy inverse classique, **dans `.env`**, indiquez aussi quel proxy croire (`FORWARDED_ALLOW_IPS`) ou quel en-tête contient l’adresse du visiteur (`LIBREFOLIO_CLIENT_IP_HEADER`) : sinon, LibreFolio voit chaque visiteur avec l’adresse du proxy, et la consigne ainsi dans le journal et dans les vérifications de sécurité. Voir [L’adresse du visiteur](../connection_proxy/visitor_address.md#client-address).

Dans la configuration du proxy, ne compressez pas une seconde fois : LibreFolio compresse déjà en gzip (JSON de l’API, JavaScript et CSS, pages de la documentation) et envoie tel quel les images et le flux en direct de la recherche d’actifs.

---

## 🔗 Voir aussi {: #related }

- 📄 **[Guide d’installation](../../user/installation.md)** — Première installation, Variantes d’image
- 📄 **[Outils en ligne de commande](../cli_tools/index.md)** — Appliquer les migrations, Correctifs post-migration
- 📄 **[Sauvegardes](../cli_backup/docker.md#backup-docker)** — Sauvegarder avec Docker
- 📄 **[Organisation du système de fichiers](../filesystem.md)** — Ce qu’il faut sauvegarder
- 📄 **[Vérifier la sécurité de la connexion](../connection_checks.md)** — Derrière un proxy inverse, L’adresse du visiteur
