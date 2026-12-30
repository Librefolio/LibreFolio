# 🖥️ Serveur, données et journaux {: #server-and-logs }

## `PORT` {: #port }

Port du serveur web. Avec Docker Compose, le port ouvert sur l'hôte : le conteneur écoute toujours sur `6040`.

**Valeur par défaut**: `6040`.

## `TEST_PORT` {: #test-port }

Port du serveur de test (`./dev.py server --test`).

**Valeur par défaut**: `6041`.

## `LIBREFOLIO_DATA_DIR` {: #librefolio-data-dir }

Dossier de la base de données, des fichiers téléversés, des rapports de courtiers et des journaux ; un chemin relatif part du dossier du projet.

**Valeur par défaut**: `./backend/data/prod`.

**`LIBREFOLIO_DATA_DIR` avec Docker** : fixé à `/app/backend/data/prod-docker`. Pour déplacer les données sur l'hôte, **dans `docker-compose.yml`**, modifiez la partie gauche du volume `./LibreFolio-data`.

## `LIBREFOLIO_WORK_DIR` {: #librefolio-work-dir }

Dossier des fichiers dont une sauvegarde ou une vérification de restauration n'a besoin que pendant son exécution : la copie de la base de données, l'archive en construction, une archive téléversée. Définissez-le lorsque le dossier par défaut est en RAM ou sur un disque trop petit pour une sauvegarde. Voir [Le dossier de travail](../filesystem.md#work-folder).

**Valeur par défaut** : `librefolio-<user id>/` dans le dossier temporaire du système (`TMPDIR`, sinon `/tmp`), comme `/tmp/librefolio-1000/` : chaque utilisateur de la machine a le sien.

- 📁 LibreFolio ajoute un sous-dossier par instance, huit caractères calculés à partir du chemin du répertoire de données : deux instances sur une même machine n'en partagent jamais un.
- 🔒 Un chemin absolu, jamais à l'intérieur du répertoire de données ni dans un dossier qui le contient. Ce doit être un vrai dossier (pas un lien), appartenant à l'utilisateur sous lequel LibreFolio s'exécute, avec les permissions `0700` ; LibreFolio le crée ainsi lorsqu'il manque.
- ⛔ Un dossier qui enfreint une règle arrête le serveur au démarrage. Le journal nomme le dossier et la variable à changer.

!!! warning "🧠 Un dossier temporaire en RAM"

    Sur beaucoup de systèmes Linux, `/tmp` est un disque en RAM (`tmpfs`) : exécutez `findmnt /tmp` pour le voir. Une grosse sauvegarde y remplit la mémoire de la machine. Faites pointer `LIBREFOLIO_WORK_DIR` vers un dossier sur disque que l'utilisateur de LibreFolio peut créer, comme `/home/librefolio/work`, ou créez-le d'abord, appartenant à cet utilisateur, avec `chmod 700`.

## `LIBREFOLIO_CACHE_DIR` {: #librefolio-cache-dir }

Dossier des copies que LibreFolio peut télécharger de nouveau, comme les polices de l'aperçu PDF. Voir [Le dossier de cache](../filesystem.md#cache).

**Valeur par défaut** : `librefolio-cache-<user id>/` dans le dossier temporaire du système (`TMPDIR`, sinon `/tmp`).

Le même sous-dossier par instance et les mêmes règles que [`LIBREFOLIO_WORK_DIR`](#librefolio-work-dir). LibreFolio ne le vide jamais.

## `SQLITE_TMPDIR` {: #sqlite-tmpdir }

Dossier des fichiers temporaires que SQLite écrit pour les grosses requêtes. Ils contiennent vos données, donc par défaut ils restent dans le répertoire de données. Laissez-le non défini. Voir [`.sqlite-tmp/`](../filesystem.md#sqlite-tmp).

**Valeur par défaut** : _non défini_ : `.sqlite-tmp/` dans le répertoire de données, vidé à chaque démarrage.

Un dossier que vous définissez est utilisé tel quel : LibreFolio ne le vide jamais.

## `LOG_LEVEL` {: #log-level }

Ce que le serveur écrit dans les journaux : `TRACE`, `DEBUG`, `INFO`, `WARNING`, `ERROR` ou `CRITICAL`.

**Valeur par défaut**: `INFO`.

À `DEBUG` ou `TRACE`, l'application web écrit aussi dans la console du navigateur chaque appel au serveur ayant échoué, y compris un appel refusé (une réponse `4xx`) ; aux autres niveaux, seulement les erreurs du serveur, les appels restés sans réponse et les réponses qu'elle ne peut pas lire.

## `PREVIEW_CACHE_MAX_MB` {: #preview-cache-max-mb }

Mémoire, en Mo, du cache d'aperçus d'images, pour chaque processus serveur.

**Valeur par défaut**: `50`.

## `LIBREFOLIO_AI_EXPORT_PROCESSES` {: #librefolio-ai-export-processes }

Le nombre maximal de processus qu'un [Export IA](../../user/ai-export/index.md) peut utiliser pour calculer les indicateurs de vos actifs, serveur compris. Avec plus de processus il finit plus tôt, mais utilise plus de mémoire et plus de CPU ; `1` laisse tout au serveur et utilise le moins de CPU.

**Valeur par défaut**: _non définie_ : LibreFolio choisit, selon le nombre d'actifs, les CPU et la mémoire libre.

- C'est un plafond : avec un nombre plus élevé, LibreFolio n'utilise toujours que ce que la machine peut donner.
- Quand LibreFolio voit que ses CPU appartiennent à un seul cœur de processeur, même s'il y en a deux, le serveur travaille déjà seul.
- `2`, c'est le serveur et un autre processus au travail. À partir de `3`, un processus de plus distribue le travail sans calculer : avec `4`, vous en voyez cinq.
- Un texte, `0` ou un nombre négatif est écrit dans le journal au démarrage et ne compte pas.
