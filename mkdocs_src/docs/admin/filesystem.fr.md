# 📂 Structure du système de fichiers

Tout ce que LibreFolio stocke réside dans un seul **répertoire de données** : base de données, fichiers téléversés, rapports de courtier, journaux et clé d'instance.
Le connaître suffit pour les sauvegardes et la maintenance. Ce dont une sauvegarde n'a besoin que pendant son exécution, et les copies qui peuvent être téléchargées à nouveau, vivent en dehors : [Dossiers en dehors du répertoire de données](#outside-folders).

**Où se trouve-t-il.** Dans la suite de la page, `<data>` désigne ce dossier :

| Installation | `<data>` sur l'hôte | `<data>` dans le conteneur |
| --- | --- | --- |
| Hôte (Pipenv) | `backend/data/prod/` dans le dossier du projet, ou le chemin indiqué dans `LIBREFOLIO_DATA_DIR` | — |
| Docker Compose | `LibreFolio-data/` à côté de `docker-compose.yml` | `/app/backend/data/prod-docker` |

---

## 🗂️ Arborescence des répertoires

```text
backend/data/
├── 📂 prod/                          # Production data (default)
│   ├── 🗃️ sqlite/
│   │   └── 📄 app.db                 # Main SQLite database (WAL mode)
│   ├── 🖼️ custom-uploads/            # Files uploaded in the app
│   ├── 📊 broker_reports/
│   │   ├── 📥 uploaded/              # Reports waiting to be read
│   │   ├── ✅ parsed/                # Reports read successfully
│   │   └── ❌ failed/                # Reports that could not be read
│   ├── 📝 logs/                      # Application log files
│   ├── 💾 backups/                   # Backups kept by LibreFolio, one folder each
│   ├── ♻️ .restore/                  # Created by a restore check, not part of any backup
│   ├── 🎭 scenario_catalog/          # Optional: your own stress scenarios
│   ├── 🧮 .sqlite-tmp/               # SQLite's temporary files, emptied at every start
│   ├── 🔐 secrets/                   # Created when LibreFolio first needs the key
│   │   └── 🔑 instance.key           # The instance key: back it up, never change it
│   ├── 📋 scheduler_state.json       # Scheduled syncs: last run, pending retry
│   ├── 🕒 data_changed.json          # When your data last changed, not part of any backup
│   ├── 🚦 attempt_limits.sqlite3     # Recent attempts the limits count, not part of any backup
│   └── 🎫 panel_tickets.sqlite3      # Only with a hosting panel: tickets already used
│
└── 🧪 test/                          # Test data (completely isolated)
    ├── 🗃️ sqlite/app.db
    ├── 🖼️ custom-uploads/
    ├── 📊 broker_reports/
    └── 📝 logs/
```

| Dossier | Ce qu'il contient | Qui l'écrit ou le lit |
| --- | --- | --- |
| 🗃️ `sqlite/` | `app.db` : utilisateurs, courtiers, transactions, actifs, prix, taux de change, paramètres | Le serveur |
| 🖼️ `custom-uploads/` | Fichiers téléversés dans l'application (comme ceux de la page **Fichiers**) et avatars par défaut | L'application |
| 📊 `broker_reports/` | Les rapports de courtier téléversés, triés par statut puis par courtier | L'import |
| 📝 `logs/` | `librefolio.log` et ses archives hebdomadaires | Le serveur écrit, vous lisez |
| 💾 `backups/` | Les sauvegardes conservées sur le serveur, un dossier par sauvegarde | Sauvegarde et restauration |
| 🎭 `scenario_catalog/` | Vos propres scénarios de stress, si vous en avez ajouté | Vous |
| 🧮 `.sqlite-tmp/` | Les fichiers temporaires de SQLite, pendant les grosses requêtes | Le serveur et la ligne de commande |
| 🔐 `secrets/` | `instance.key`, la clé d'instance | LibreFolio, la première fois qu'il a besoin de la clé |
| ♻️ `.restore/` | Les rapports des archives vérifiées pour une restauration, la restauration en attente du prochain démarrage | Restauration |
| 📋 `scheduler_state.json` | Dernière exécution et nouvelle tentative en attente des synchronisations planifiées | Les synchronisations planifiées |
| 🕒 `data_changed.json` | Le moment du dernier changement de vos données, pour qu'un service d'hébergement sache s'il doit les copier à nouveau (avec son fichier de verrou vide `.data_changed.lock`) | Le serveur et la ligne de commande |
| 🚦 `attempt_limits.sqlite3` | Les connexions échouées et les e-mails récents que les limites comptent (petit fichier SQLite, `0600`) | Le serveur, à la première connexion ou au premier e-mail |
| 🎫 `panel_tickets.sqlite3` | Le registre des tickets qu'un panneau d'hébergement a déjà acceptés (petit fichier SQLite, `0600`) | Le serveur, à la première utilisation d'un ticket de panneau |

---

## 📖 Contenu de chaque répertoire

### 🗃️ `sqlite/`

- 📎 `app.db-wal` et `app.db-shm` : fichiers de travail de SQLite (mode WAL), présents pendant que le serveur tourne. Ne copiez jamais `app.db` seul lorsque le serveur est démarré.
- 🔒 `app.db.migrate.lock` : fichier vide utilisé au démarrage et par les commandes `db` qui modifient la base de données, pour qu'un seul processus à la fois la crée ou la migre ; laissez-le en place.
- 🔒 `app.db.post-migration.lock` : fichier vide utilisé au démarrage, laissez-le en place.
- 🗑️ `app.db.pre-<fix>-<UTC time>.bak` : copie conservée après l'échec d'une [correction post-migration](cli_tools/post_migration_fixes.md#post-migration-fixes). Supprimez-la dès que vous n'en avez plus besoin.

### 🖼️ `custom-uploads/`

Chaque fichier a un nom aléatoire et un `.json` à côté qui le décrit : gardez les paires ensemble.

### 📊 `broker_reports/`

Un rapport passe de `uploaded/` à `parsed/` ou `failed/` : l'original se trouve toujours dans l'un des trois. À l'intérieur de chacun d'eux se trouve un dossier `broker_<id>/` par courtier, contenant le rapport sous la forme `<uuid>.<ext>` avec un `<uuid>.json` à côté.

- **📥 `uploaded/`** — en attente de lecture
- **✅ `parsed/`** — lu avec succès
- **❌ `failed/`** — n'a pas pu être lu, conservé pour que vous puissiez vérifier pourquoi

### 📝 `logs/`

- 📄 `librefolio.log` : un enregistrement JSON par ligne ; le serveur affiche aussi le journal dans la console.
- 🗓️ Chaque lundi (UTC), le fichier est archivé et compressé (`.gz`) ; les 52 dernières archives, soit un an, sont conservées.

**Quelle quantité écrire.** Dans le fichier **`.env`** de LibreFolio (valeur par défaut `INFO`) :

```env
LOG_LEVEL=INFO
```

??? info "📶 Niveaux de journalisation — ce que chacun enregistre"

    Chaque niveau enregistre également tous les niveaux plus graves.

    | Niveau | Ce qu'il capture |
    |-------|-----------------|
    | 🔬 `TRACE` | Données granulaires à haute fréquence : taux de change individuels analysés, points de prix par actif |
    | 🐛 `DEBUG` | Détails internes opérationnels : quel fournisseur a été utilisé, résultats intermédiaires, décisions algorithmiques |
    | ℹ️ `INFO` *(par défaut)* | Opérations utilisateur significatives : synchronisation terminée, import, connexion, ressource créée/supprimée |
    | ⚠️ `WARNING` | Anomalies récupérables : fallback activé, données optionnelles manquantes, mode dégradé |
    | ❌ `ERROR` | Erreurs gérées : opérations échouées, corruption de données, fournisseur injoignable |
    | 💀 `CRITICAL` | Erreurs fatales qui arrêtent le processus |

    - **Production** : `LOG_LEVEL=INFO` — signal propre, sans bruit
    - **Dépannage** : `LOG_LEVEL=DEBUG` — voyez ce que le système décide
    - **Débogage approfondi FX/prix** : `LOG_LEVEL=TRACE` — voyez chaque point de données individuel

**Lire le journal.** Chaque ligne est un objet JSON : message dans `event`, niveau dans `level`, heure (UTC) dans `timestamp`, trace d'exception dans `exception`.

Une ligne écrite pendant une requête porte son `request_id` ; quand quelque chose échoue, le même identifiant parvient au navigateur : en-tête `X-Request-Id` de la réponse, corps de l'erreur du serveur, ligne `[API]` dans la console du navigateur (outils de développement, **Console**).

1. **Demandez l'identifiant** à l'utilisateur qui signale l'erreur.
2. **Dans le dossier `<data>/logs/`**, lisez ses lignes avec [jq](https://jqlang.org/) :

    ```bash
    # Every line of one request
    jq -cR 'fromjson? | select(.request_id == "3f2a9c0d41b7e865")' librefolio.log

    # The errors, each followed by its traceback
    jq -rR 'fromjson? | select(.level == "ERROR" or .level == "CRITICAL") | "\(.timestamp) \(.request_id // "-") \(.event)", (.exception // empty)' librefolio.log
    ```

    Une ligne de requête échouée nomme la méthode et le chemin, jamais la chaîne de requête, les en-têtes ou le corps.

- `fromjson?` ignore les lignes qui ne sont pas du JSON, comme celles des bibliothèques utilisées par LibreFolio.
- Semaine archivée : `gzip -dc librefolio.log.2026-10-12.gz | jq -cR …`.

### ♻️ `.restore/`

Créé la première fois qu'une archive est vérifiée pour une restauration, avec les droits `0700`. Il contient les rapports des archives vérifiées et la restauration confirmée pour le prochain démarrage ; les copies ouvertes sont dans le [dossier de travail](#work-folder). Il ne fait jamais partie d'une [sauvegarde](backup_restore/index.md) : n'y touchez pas.

La sauvegarde de sécurité que le démarrage d'une restauration fait avant de remplacer les données est une sauvegarde ordinaire dans `backups/`, `pre-restore` dans le nom de son dossier, supprimée une fois la restauration réglée ([Le démarrage après une restauration](backup_restore/next_start.md#what-changes)).

### 🚦 `attempt_limits.sqlite3` {: #attempt-limits }

Les tentatives sur lesquelles reposent les limites des [connexions échouées](configuration_accounts/login_limit.md#login-limit) et des [e-mails](configuration/email.md#librefolio-smtp-max-per-hour), conservées tant qu'elles comptent. Il ne contient aucun nom d'utilisateur, e-mail ou adresse sous forme lisible. Il n'est pas inclus dans une [sauvegarde](backup_restore/index.md) et une restauration n'y touche pas ; il peut être omis d'une copie manuelle.

Si LibreFolio ne peut pas utiliser le fichier, les limites s'appliquent quand même, comptées en mémoire jusqu'à ce qu'il le puisse, et le journal contient un avertissement : *The file of the counted attempts cannot be used*.

### 🎫 `panel_tickets.sqlite3`

Présent uniquement lorsqu'un panneau d'hébergement ouvre votre instance. Il n'est pas inclus dans une [sauvegarde](backup_restore/index.md) et une restauration n'y touche pas ; il peut être omis d'une copie manuelle.

### 🧮 `.sqlite-tmp/` {: #sqlite-tmp }

SQLite y écrit les fichiers temporaires d'une grosse requête. Ils contiennent vos données, donc ils restent dans le répertoire de données, en `0700`. LibreFolio vide le dossier à chaque démarrage ; avec [`SQLITE_TMPDIR`](configuration/server.md#sqlite-tmpdir) défini, SQLite utilise ce dossier à la place.

### 🔐 `secrets/`

- 🔑 `instance.key` est la [clé d'instance](configuration_secrets/instance_key.md#instance-key), à partir de laquelle LibreFolio dérive ses clés de chiffrement. Si elle est absente, LibreFolio la traite comme une première utilisation : il crée une nouvelle clé et ce qui a été chiffré avec l'ancienne ne peut plus être lu.
- 🔒 Dossier en `0700`, fichier en `0600`, appartenant à l'utilisateur qui exécute LibreFolio. Sinon, le [journal de démarrage](configuration_security/startup_checks.md#startup-checks) contient un avertissement, ou une erreur si LibreFolio lui-même ne peut pas les ouvrir.
- ⛔ Ne modifiez, ne remplacez ni ne supprimez jamais le fichier `instance.key` en cours d'utilisation. Si elle est endommagée, ou si LibreFolio a déjà remplacé une clé perdue par une nouvelle : arrêtez LibreFolio et remettez votre copie en place avant que quiconque ne saisisse à nouveau un secret de plugin, voir [La clé d'instance](configuration_secrets/instance_key.md#instance-key).
- ♻️ Quand vous restaurez le répertoire de données, remettez `secrets/` avec lui avant de démarrer LibreFolio. Ne démarrez jamais LibreFolio sur des données restaurées sans leur `secrets/`.
- ⚙️ Avec la clé dans `LIBREFOLIO_INSTANCE_KEY` ou `LIBREFOLIO_INSTANCE_KEY_FILE`, LibreFolio n'utilise pas ce dossier.

🔗 Pour les développeurs : [Le répertoire de données sur le disque](../developer/architecture/database/data_directory.md#data-directory) — chaque fichier, son format et le code qui l'écrit, `scenario_catalog/` inclus.

---

## 📁 Dossiers en dehors du répertoire de données {: #outside-folders }

Deux dossiers ne contiennent rien que vous puissiez perdre, donc ils restent hors du disque de vos données. Chacun a un sous-dossier par instance ; où ils se trouvent, et les règles qu'ils suivent : [`LIBREFOLIO_WORK_DIR`](configuration/server.md#librefolio-work-dir) et [`LIBREFOLIO_CACHE_DIR`](configuration/server.md#librefolio-cache-dir).

### 🛠️ Le dossier de travail {: #work-folder }

Par défaut `/tmp/librefolio-<user id>/<instance>/`. Son dossier `jobs/` contient, pendant l'exécution du travail :

- 💾 une sauvegarde en construction (`backup-<id>/`) : la copie de la base de données, l'archive et, pour une sauvegarde sécurisée ou scellée, son `.lfbk` ou son `.tar` ;
- ♻️ les archives téléversées pour une vérification de restauration (`upload/`), une archive sécurisée déchiffrée pour être vérifiée (`check-<id>/`) et la copie ouverte d'une archive vérifiée (`stage-<id>/`) ;
- 🔎 l'archive déchiffrée de `./dev.py backup inspect` (`inspect-<random>/`).

Chaque démarrage de LibreFolio vide `jobs/`, sauf ce qu'une sauvegarde ou une vérification en cours utilise encore et la copie d'une restauration confirmée : une vérification non confirmée ne survit pas à un redémarrage. Un redémarrage qui vide lui-même le dossier de travail, comme un conteneur recréé, fait perdre aussi la copie d'une restauration confirmée, et son démarrage l'annule (`stage_missing`). Une sauvegarde conservée sur le serveur passe dans `backups/` une fois construite ; une sauvegarde non conservée, comme `backup create -o`, reste hors du disque de vos données. L'espace nécessaire à une sauvegarde, et où : [L'espace nécessaire à une sauvegarde](backup_restore/space.md#backup-space).

### 🗄️ Le dossier de cache {: #cache }

Par défaut `/tmp/librefolio-cache-<user id>/<instance>/`.

- 🔤 `pdf-fonts/` : les polices chinoises, japonaises et coréennes que l'aperçu PDF télécharge à la première utilisation, voir [La Content-Security-Policy](configuration_security/csp.md#csp).
- 🖼️ `icons/` : les copies des icônes hébergées sur d'autres sites (courtiers, actifs, sources de données, avatars), que l'application affiche depuis ce dossier. LibreFolio le maintient sous 20 Mo.

Supprimer le dossier ne fait rien perdre : les polices et les icônes sont téléchargées à nouveau lorsqu'une page en a besoin. Il ne fait pas partie d'une [sauvegarde](backup_restore/index.md).

!!! info "🐳 Avec Docker"

    `/tmp` est le disque propre du conteneur, pas de la RAM : les deux dossiers disparaissent quand le conteneur est recréé, par exemple lors d'une mise à jour. Un dossier de l'hôte monté pour l'un d'eux doit appartenir à l'utilisateur du conteneur ([Utilisateur et permissions](docker_advanced/permissions.md#user-and-permissions)), avec les permissions `0700`.

---

## 🌍 Variables d'environnement

**Hôte, dans le fichier `.env` de LibreFolio**. Un chemin relatif part du dossier du projet :

```env
LIBREFOLIO_DATA_DIR=/path/to/data        # production data directory
LIBREFOLIO_TEST_DATA_DIR=/path/to/test   # test data directory
```

**Docker Compose, dans `docker-compose.yml`.** Le chemin à l'intérieur du conteneur est fixe : pour conserver les données ailleurs sur l'hôte, modifiez la partie gauche du volume.

```yaml
- ./LibreFolio-data:/app/backend/data/prod-docker
```

Les autres variables et le fichier `.env` : [Configuration](configuration/index.md).

---

## 💾 Sauvegarde {: #backup }

La méthode recommandée est une archive de sauvegarde, réalisée pendant que LibreFolio continue de fonctionner : [Sauvegarde, restauration et déplacement de votre instance](backup_restore/index.md).

```mermaid
flowchart LR
    subgraph A [Dans chaque archive de sauvegarde]
        DB["sqlite/app.db"]
        UP["custom-uploads/"]
        BR["broker_reports/"]
        SC["scenario_catalog/"]
    end
    subgraph S [Uniquement dans une archive sécurisée]
        K["secrets/instance.key"]
    end
    subgraph N [Jamais dans une archive]
        L["logs/"]
        C[".sqlite-tmp/"]
        B["backups/"]
        R[".restore/"]
        T["scheduler_state.json<br/>attempt_limits.sqlite3<br/>panel_tickets.sqlite3"]
    end
```

Une archive contient ce que vous ne pourriez pas récupérer ; le reste est reconstruit, ou n'appartient qu'à ce serveur. La clé d'instance ne va que dans une archive sécurisée, chiffrée avec son mot de passe.

- **En ligne de commande**, `./dev.py backup create` : un zip de la base de données, des fichiers téléversés, des rapports de courtier et des scénarios de stress, par défaut dans un dossier qui lui est propre dans `<data>/backups/`. Voir [Sauvegarder l'instance](cli_backup/index.md#backup) et, pour la commande dans le conteneur, [Sauvegarder avec Docker](cli_backup/docker.md#backup-docker).
- L'archive **exclut `secrets/`**, que vous sauvegardez séparément ([Ce qu'il faut sauvegarder](#what-to-back-up)), sauf si vous la rendez [sécurisée](backup_restore/secure.md#secure) avec `--encrypt` : une archive sécurisée contient la clé d'instance générée par LibreFolio.
- L'alternative consiste à copier le répertoire de données à la main, comme ci-dessous.

### 📦 Copie à la main {: #copy-by-hand }

1. **Arrêtez le serveur**, pour la cohérence de la base de données.
2. **Depuis le dossier du projet**, copiez tout le répertoire de données :

    ```bash
    # Stop the server first (to ensure database consistency)
    cp -r backend/data/prod/ /path/to/backup/librefolio-$(date +%Y%m%d)/
    ```

    Résultat : une copie complète et datée de `<data>`.

Cette copie, comme celle de Docker ci-dessous, inclut aussi `backups/`, avec toutes les sauvegardes que LibreFolio y conserve ([Sauvegardes conservées sur le serveur](backup_restore/kept.md#kept-backups)) : supprimez d'abord celles dont vous n'avez plus besoin, configurez le [nettoyage automatique](backup_restore/kept.md#backup-cleanup), ou excluez le dossier.

### 🐳 Sauvegarde Docker

Le répertoire de données est le dossier `LibreFolio-data/` sur l'hôte : aucune commande de copie Docker.

1. **Depuis le dossier de `docker-compose.yml`**, arrêtez le conteneur, copiez, redémarrez :

    ```bash
    docker compose stop librefolio
    cp -r ./LibreFolio-data/ /path/to/backup/librefolio-$(date +%Y%m%d)/
    docker compose start librefolio
    ```

    Résultat : une copie cohérente ; le serveur ne reste arrêté que pendant la durée de la copie.

??? tip "🔄 Sauvegarder la base de données sans arrêter le serveur"

    La sauvegarde en ligne de SQLite réalise une copie cohérente pendant que le serveur tourne. Elle nécessite l'outil `sqlite3` :

    ```bash
    sqlite3 backend/data/prod/sqlite/app.db ".backup '/path/to/backup/app.db'"
    ```

    Avec Docker, la base de données est `./LibreFolio-data/sqlite/app.db`. Cette commande ne copie que la base de données : copiez les dossiers listés ci-dessous comme d'habitude.

### ✅ Ce qu'il faut sauvegarder {: #what-to-back-up }

Au minimum, sauvegardez :

1. **`sqlite/app.db`** — Toutes vos données (utilisateurs, transactions, paramètres, taux de change)
2. **`custom-uploads/`** — Fichiers téléversés par l'utilisateur (avatars, documents)
3. **`broker_reports/`** — Les rapports de courtier originaux, au cas où vous auriez besoin de les importer à nouveau
4. **`scenario_catalog/`** — Vos propres scénarios de stress, si vous en avez ajouté
5. **`secrets/`** — La clé d'instance, si LibreFolio l'a créée

!!! warning "🔑 Conservez `secrets/` avec les données, et gardez-le privé"

    Sauvegardez `secrets/` avec la base de données et gardez les copies aussi privées que la base de données. Ne modifiez ni ne supprimez jamais la clé d'instance en cours d'utilisation : ce qui est chiffré avec elle ne peut plus être lu. Lors d'une restauration, remettez `secrets/` avec les données avant de démarrer LibreFolio.

    Seul l'utilisateur qui exécute LibreFolio peut ouvrir `secrets/`. Il en va de même pour `backups/`, créé au premier démarrage, et `.restore/`, créé la première fois qu'une archive est vérifiée pour une restauration : LibreFolio crée les deux avec les droits `0700`, et les archives dans `backups/` avec les droits `0600`.

    Si `cp` signale `Permission denied` dans l'un d'eux, par exemple avec Docker lorsque votre utilisateur hôte n'est pas celui du conteneur, copiez en tant que root et conservez les permissions : `sudo cp -a`. La suppression d'une ancienne archive de `backups/` échoue de la même manière : utilisez `sudo rm`.

Si l'espace de stockage est limité, conservez au moins `sqlite/app.db`, qui contient toutes les données structurées, et le petit dossier `secrets/` : les fichiers et les rapports peuvent être téléversés à nouveau si vous les avez encore.
