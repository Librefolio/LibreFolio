# 🛠️ Outils en ligne de commande

`dev.py` exécute les tâches d’administration : démarrer le serveur, gérer les utilisateurs et les invitations, maintenir la base de données, sauvegarder l’instance. Chaque section indique **où** exécuter la commande et quand le serveur doit être arrêté.

!!! tip "Où exécuter les commandes"

    | Installation | Où | Forme de la commande |
    | --- | --- | --- |
    | **Sur l’hôte** | Terminal sur le serveur, dans le dossier LibreFolio (la racine du projet), environnement Pipenv | `pipenv run ./dev.py <command>` — ou `./dev.py <command>` après `pipenv shell` |
    | **Docker, serveur en cours d’exécution** | Terminal sur l’hôte, dans le dossier de `docker-compose.yml` | `docker compose exec librefolio python dev.py <command>` |
    | **Docker, serveur arrêté** | Même terminal | `docker compose stop librefolio`, puis `docker compose run --rm librefolio python dev.py <command>` (conteneur ponctuel), puis `docker compose start librefolio` |

    - Il n’y a pas de `pipenv run` dans le conteneur : l’image installe les dépendances globalement.
    - `docker compose exec` exécute la commande en tant que root. Depuis une copie des sources, `./dev.py docker exec <command>` l’exécute à la place en tant qu’utilisateur du serveur ([détails](docker_advanced.md#docker-exec)).
    - Les commandes `user`, `db current`, `db check`, `db currencies`, `backup create`, `backup inspect`, `backup restore`, `backup decrypt` et `backup pending` fonctionnent dans l’image ([Sauvegarder avec Docker](cli_backup/docker.md#backup-docker)). `db upgrade` et `db downgrade` nécessitent l’arrêt du serveur, donc la troisième forme ([Appliquer les migrations](#apply-migrations)). Les commandes de développement telles que `test` ne font pas partie de l’image.

!!! info "📚 Ce guide est réparti sur plusieurs pages"

    Outre cette page : [Outils d’administration en ligne de commande : sauvegardes](cli_backup/index.md), [Utilisateurs en ligne de commande](users/command_line.md).

---

## 🖥️ Démarrer le serveur {: #start-the-server }

**Sur l’hôte**, dans le terminal du serveur, dossier LibreFolio. Dans Docker, le serveur est le processus principal du conteneur : `docker compose up -d` le démarre.

```bash
# Démarrage standard, un worker
pipenv run ./dev.py server

# Dimensionner les workers selon les CPU (`auto` et `0` font la même chose)
pipenv run ./dev.py server --workers auto

# Ou définir le nombre de workers
pipenv run ./dev.py server --workers 4

# Écouter sur un autre port (par défaut : PORT de .env, sinon 6040)
pipenv run ./dev.py server --port 8080

# Tuer ce qui occupe déjà le port, puis démarrer
pipenv run ./dev.py server --force
```

Le serveur répond sur le port choisi (`PORT` de `.env`, sinon 6040).

- 🧮 Davantage de workers servent davantage de requêtes à la fois : utilisez-les sur toute machine disposant de plus d’un CPU. `auto` démarre $\max(1,\ 2\,(n-1))$ workers sur $n$ CPU.
- ⏳ Au premier démarrage, ou lorsqu’elles sont obsolètes, le serveur construit l’interface web et cette documentation : cela prend quelques minutes. Si l’interface ne se construit pas, le serveur ne démarre pas.
- 🔑 Un redémarrage déconnecte tout le monde, sauf si `JWT_SECRET` est défini dans `.env` ([Configuration](configuration/index.md)).
- ⏹️ Ctrl+C arrête proprement le serveur : `dev.py` lui accorde le [délai d’arrêt](configuration_security/shutdown.md#shutdown) plus 2 secondes (10 secondes par défaut), puis le termine ; un second Ctrl+C le termine immédiatement. Un SIGTERM envoyé à `dev.py` seul, par un superviseur de processus par exemple, bénéficie de la même attente : `dev.py` le transmet au serveur.

??? note "⚙️ Autres options du serveur — rarement nécessaires"

    | Option | Ce qu’elle fait |
    | --- | --- |
    | `--host HOST` | Adresse d’écoute (par défaut : `HOST` de l’environnement ou de `.env`, sinon `0.0.0.0`) |
    | `--data-dir PATH` | Un autre répertoire de données pour cette exécution, au lieu de `LIBREFOLIO_DATA_DIR` |
    | `--no-scheduler` | Démarre sans les synchronisations planifiées des prix et des taux de change |
    | `--rebuild`, `-r` | Reconstruit l’interface web même lorsqu’elle semble à jour |
    | `--debug`, `-d` | Journaux `DEBUG`, une construction de débogage de l’interface web et des pages de documentation de l’API (`/api/v1/docs`, `/api/v1/redoc`), sinon désactivé |

    Formes courtes : `-w` pour `--workers`, `-p` pour `--port`, `-f` pour `--force`. `--test`, `--coverage` et `--no-reload` sont des options de développement : `pipenv run ./dev.py server --help` les liste toutes.

---

## 🗄️ Maintenir la base de données

### ⬆️ Appliquer les migrations {: #apply-migrations }

Chaque démarrage du serveur applique lui-même les migrations en attente : vous devez rarement le faire à la main.

**Sur l’hôte**, dans le terminal du serveur, dossier LibreFolio, **avec le serveur arrêté** : `db upgrade` refuse de s’exécuter tant que le serveur répond sur le port configuré. `db current`, `db check` et `db currencies` ne changent rien et s’exécutent aussi avec le serveur démarré.

```bash
# Appliquer les migrations en attente
pipenv run ./dev.py db upgrade

# Afficher la migration à laquelle se trouve la base de données
pipenv run ./dev.py db current

# Rechercher les contraintes CHECK manquantes : ne change rien, quitte avec le code de sortie 1 s’il y en a
pipenv run ./dev.py db check

# Vérifier que le fichier n’est pas endommagé, comme une restauration vérifie une archive (intégrité, clés étrangères,
# texte qui n’est pas en UTF-8, migration) : lecture seule, quitte avec le code de sortie 1 s’il trouve quelque chose
pipenv run ./dev.py db check --integrity

# Lister les codes de devise qui ne sont pas des codes ISO : ne change rien, quitte avec le code de sortie 1 s’il y en a
pipenv run ./dev.py db currencies

# Mettre à niveau et vérifier un autre fichier de base de données, par exemple une copie
pipenv run ./dev.py db upgrade /path/to/copy/app.db
pipenv run ./dev.py db check /path/to/copy/app.db
```

`db upgrade` amène la base de données à la dernière migration ; `db current` affiche celle où elle se trouve.

- 📄 Sans chemin, les commandes utilisent la base de données configurée. Un chemin désigne un autre fichier SQLite : un chemin relatif part de la racine du projet, quel que soit le dossier depuis lequel vous exécutez la commande. Le fichier doit exister, sauf pour `db upgrade`, qui le crée (dossier compris) et le met à jour.
- 🐳 **Dans Docker**, le chemin se trouve à l’intérieur du conteneur : `LibreFolio-data/` correspond à `/app/backend/data/prod-docker`, la base de données est `sqlite/app.db` dans ce dossier. `db current`, `db check` et `db currencies` : serveur en cours d’exécution, `docker compose exec librefolio python dev.py db current <path>`. `db upgrade` et `db downgrade` : serveur arrêté (`docker compose stop librefolio`), puis un conteneur ponctuel, `docker compose run --rm librefolio python dev.py db upgrade <path>` ([détails](docker_advanced.md#docker-exec)).

### 🔤 Deux comptes avec la même adresse e-mail {: #email-case-conflict }

Une adresse e-mail n’appartient qu’à un seul compte, quelles que soient les majuscules. Si la base de données d’une version antérieure contient deux comptes dont les adresses ne diffèrent que par les majuscules (`Anna@example.com` et `anna@example.com`), la mise à niveau s’arrête à la migration qui vérifie ce point et le serveur ne démarre pas. Les migrations précédentes restent appliquées, aucun compte n’est modifié, le démarrage suivant reprend à partir de là. Le journal (ou la sortie de `db upgrade`) nomme les comptes par id et nom d’utilisateur, jamais par adresse ; un `;` sépare un groupe du suivant :

```text
Email addresses must be unique regardless of case (release 1.3), and these accounts share one apart from upper and lower case: #3 'anna', #8 'anna_work'. Give all but one account of each group another address with …
```

LibreFolio ne fusionne jamais deux comptes : donnez une autre adresse à tous les comptes de chaque groupe sauf un, puis redémarrez LibreFolio.

=== "Sur l’hôte"

    Dans le terminal du serveur, dossier LibreFolio :

    ```bash
    pipenv run ./dev.py user set-email <username> <new_email>
    ```

=== "Docker"

    Dans le dossier de `docker-compose.yml`. Le serveur est le processus principal du conteneur, donc le conteneur ne reste pas actif et `docker compose exec` est inutile : utilisez un conteneur ponctuel.

    ```bash
    docker compose stop librefolio
    docker compose run --rm librefolio python dev.py user set-email <username> <new_email>
    docker compose start librefolio
    ```

### 🩹 Corrections post-migration {: #post-migration-fixes }

Juste après les migrations, chaque démarrage exécute les **corrections post-migration** : des réparations qu’une migration ne peut pas effectuer. Habituellement, il n’y a rien à faire. Dans le journal (la sortie du serveur, également enregistrée dans `logs/`), vous pouvez lire :

| Ligne de journal | Signification |
| --- | --- |
| ✅ `Post-migration fixes applied and verified` | Une réparation a été effectuée. Sur une grande base de données, ce démarrage est plus lent, une fois. |
| ⚠️ `Post-migration fix failed` | Base de données laissée en l’état, serveur démarré normalement. L’avertissement donne l’erreur et la copie de la base de données conservée à côté de l’originale jusqu’à ce que vous la supprimiez (`app.db.pre-autoincrement-20261008T101500Z.bak`). La correction est retentée au démarrage suivant. |
| 🩺 `Post-migration fixes skipped` | La copie n’a pas pu être effectuée, ou la base de données échoue au contrôle d’intégrité de SQLite. Rien n’a changé. |
| 🔗 `Foreign key violations already in the database, left as they are` | La base de données contient des références à des lignes qui n’existent plus, listées dans l’avertissement. Les corrections les laissent en l’état et s’exécutent quand même : une correction échoue uniquement sur une référence rompue qu’elle ajouterait elle-même. |

Le fichier vide `app.db.post-migration.lock`, à côté de la base de données, fait que les exécutions se relaient lorsque plusieurs workers démarrent ensemble : laissez-le en place.

Les corrections :

- **`autoincrement`** : lorsqu’un utilisateur, un courtier, un actif, une transaction, une route de conversion FX ou un événement d’actif est supprimé, son id n’est plus jamais réattribué. Pendant la conversion, la correction supprime les dossiers de rapports des courtiers qui n’existent plus, afin qu’un nouveau courtier n’en hérite pas.
- **`orphan_pair_halves`**, une fois : répare les transferts qu’une suppression de courtier a laissés sans leur autre moitié sur les courtiers restants.
    - 📈 Titres reçus du courtier supprimé → position d’ouverture au coût du transfert, à partir de la date du transfert. Le capital de ce courtier les compte à ce coût, et non à leur valeur de marché à l’arrivée, de sorte que son gain inclut aussi ce qu’ils ont gagné avant le transfert. Sans coût enregistré, ils restent sans coût et l’application signale une acquisition sans valeur d’achat : saisissez le coût dans la transaction.
    - 💶 Virements avec le courtier supprimé → dépôts ou retraits : le capital et le gain ne changent pas.
    - 📤 Titres envoyés **au** courtier supprimé : juste après les corrections, lors du même démarrage, chaque transfert devient un ajustement qui retire les titres du courtier émetteur, sans valeur : seule la quantité diminue, et le coût est comptabilisé comme une perte réalisée sur ce courtier. Une ligne de journal par transfert (`Lone transfer leg converted to an ADJUSTMENT-out without a value`). Si la base de données échoue au contrôle rapide de SQLite, ces transferts restent en l’état (`Lone transfer legs left as they are: the database failed its quick check`). Si l’étape entière échoue (`Lone transfer legs could not be converted; starting normally`), rien n’est modifié et le serveur démarre quand même.
- **`event_types`**, une fois : répare les événements d’actif dont le type n’est pas connu de LibreFolio, comme `dividend` ou `dividendo` saisis à la main dans un CSV. Jusqu’à présent, un tel événement faisait échouer le chargement de toute la liste des événements de l’actif, si bien qu’aucun n’était affiché.
    - ✅ Un type qui ne diffère que par la casse ou les espaces (`dividend`, ` Split `) est corrigé.
    - 🗑️ Un événement dont le type reste inconnu est supprimé. Une transaction liée est conservée, sans son événement : reliez-la à nouveau au bon événement si nécessaire.

??? tip "⌨️ Exécuter les corrections à la main — pour les prévisualiser ou réessayer une correction échouée"

    **Sur l’hôte**, dans le terminal du serveur, dossier LibreFolio, **avec le serveur arrêté** (le script ne le vérifie pas). Dans Docker : [Corrections post-migration avec le serveur arrêté](docker_advanced.md#post-migration-fixes).

    ```bash
    # Prévisualisation : signaler ce qui serait corrigé, ne rien changer
    pipenv run python -m backend.app.db.post_migration --dry-run

    # Appliquer les corrections
    pipenv run python -m backend.app.db.post_migration
    ```

    Le script affiche chaque correction comme `clean` (rien à faire), `would_apply` (exécution à blanc), `applied` ou `failed`, avec les dossiers de courtiers orphelins, une copie conservée et toute erreur, puis une ligne pour chaque transfert de titres envoyé à un courtier supprimé (`Lone transfer leg …`) ; il quitte avec le code de sortie `1` lorsqu’une opération a échoué. `--db PATH` et `--data-dir PATH` le pointent vers une autre base de données ou un autre répertoire de données.

    Pour voir ce que `orphan_pair_halves` fera sur votre base de données, exécutez `--dry-run` avant le premier démarrage de la nouvelle version : il affiche `Fix orphan_pair_halves: would_apply` lorsqu’il y a quelque chose à réparer, et un avertissement liste les transactions par id, regroupées par conversion (`TRANSFER->ADJUSTMENT`), avec celles qui resteront sans coût et les transferts de titres envoyés à un courtier supprimé ; ces transferts reçoivent une ligne chacun après les corrections (`would become an ADJUSTMENT-out without a value`). Le script affiche sur la console ce que le serveur écrirait dans le journal : l’avertissement et, lors d’une exécution réelle, une ligne par transaction modifiée (avec `LOG_LEVEL` à `INFO`, la valeur par défaut). Il n’écrit aucun fichier de journal : conservez sa sortie si vous voulez garder une trace de la réparation.

🔗 Fonctionnement interne des corrections : [Schéma de la base de données — Corrections post-migration](../developer/architecture/database/post_migration.md#post-migration-fixes).

### 💱 Codes de devise qui ne sont pas des codes ISO {: #currency-codes }

LibreFolio n’enregistre une devise que sous forme de code alphabétique ISO 4217 (`EUR`, `USD`). Une base de données d’une version antérieure peut aussi contenir un nom ou un code numérique, enregistré tel qu’écrit : `Euro`, `978`. Une telle valeur est toujours lisible, mais une modification qui enregistre à nouveau sa ligne est refusée tant que le code n’est pas corrigé, et ses montants ne sont pas additionnés à ceux du code ISO : `978` et `EUR` forment deux soldes. Une sauvegarde restaurée peut réintroduire de telles valeurs.

Peu après chaque démarrage, le journal avertit lorsque la base de données en contient ; LibreFolio ne les modifie pas de lui-même :

```text
Stored currency codes that are not ISO 4217 codes: an edit of their rows is refused until they are corrected (./dev.py db currencies lists them)
```

**Sur l’hôte** ou **dans Docker avec le serveur en cours d’exécution** (`docker compose exec librefolio python dev.py db currencies`) :

```bash
# Où chaque valeur est stockée, combien de lignes la contiennent et le code ISO qu’elle représente
pipenv run ./dev.py db currencies

# Un autre fichier de base de données, par exemple une copie
pipenv run ./dev.py db currencies /path/to/copy/app.db
```

La commande liste les valeurs sans rien modifier.

- 🔎 Chaque ligne nomme l’emplacement (`transactions.currency`, `assets.currency`, les étapes d’une route FX, les paramètres d’un fournisseur, la devise de base d’un utilisateur…), la valeur, le nombre de lignes qui la contiennent et le code ISO qu’elle représente : `978` correspond à `EUR`, `US DOLLAR` à `USD`.
- ➖ Un tiret : aucun code unique. Un nom partagé par deux devises (`Bolívar Soberano` : `VED` ou `VES`), une valeur qui n’est pas une devise, ou un code qui compte des centimes plutôt que des unités (`GBX`, `ZAC`, `ILA`), à ne jamais renommer simplement.
- 🔤 Un code en minuscules ou avec des espaces (`eur`) est aussi listé : la bonne devise, sous une forme que les comparaisons exactes ne repèrent pas.
- 🧱 Une valeur enregistrée sous forme d’octets bruts ou de texte qui n’est pas de l’UTF-8 valide, ce que seule une base endommagée ou fabriquée à la main contient, apparaît dans la notation SQLite (`X'455552'`) avec un tiret : ce n’est jamais un code.
- 🚦 Code de sortie `0` lorsque tous les codes sont ISO, `1` lorsqu’elle en liste certains, `2` lorsqu’elle ne peut pas lire la base de données.

### 🔧 Ajouter les paramètres globaux manquants

**Sur l’hôte** ou **dans Docker avec le serveur en cours d’exécution** :

```bash
pipenv run ./dev.py user init-settings
```

Ajoute les [paramètres globaux](settings/index.md) manquants avec leurs valeurs par défaut, comme le fait chaque démarrage, mais sans démarrer le serveur ; la commande ne modifie jamais une valeur déjà définie.

### 🧹 Réinitialiser la base de données

**Sur l’hôte**, dans le terminal du serveur, dossier LibreFolio, **avec le serveur arrêté** :

```bash
pipenv run ./dev.py db create-clean
```

!!! warning "Toutes les données seront perdues"

    `db create-clean` supprime la base de données et en crée une vide. Comme `db upgrade`, elle refuse de s’exécuter tant que le serveur est démarré. Les fichiers téléversés et les rapports de courtiers restent sur le disque : [Initialisation et réinitialisation de la base de données](host_installation.md#database-reset).

---

## 📋 Arborescence complète des commandes

```bash
# Toutes les commandes, par catégorie
pipenv run ./dev.py --help

# Les options d’une commande
pipenv run ./dev.py server --help
```

??? info "👩‍💻 Commandes pour les développeurs et la documentation"

    - **Frontend** : `pipenv run ./dev.py front build`, `front dev`, `front check` — [Développement du frontend](../developer/frontend/index.md)
    - **Tests** : `pipenv run ./dev.py test all` — [Parcours de test](../developer/test-walkthrough/index.md)
    - **Client API** : `pipenv run ./dev.py api sync` — [Vue d’ensemble de l’API](../developer/api/overview.md)
    - **i18n** : `pipenv run ./dev.py i18n audit` — [Internationalisation](../developer/frontend/i18n/index.md)
    - **Documentation** : `pipenv run ./dev.py mkdocs deploy` publie cette documentation sur GitHub Pages ; `pipenv run ./dev.py mkdocs gallery` régénère les captures d’écran avec Playwright sur un serveur de test (`--no-populate` conserve les données de test actuelles).

    La boîte à outils complète du développeur : [Guide du flux de travail du développeur](../developer/dev_workflow.md).

---

## 🔗 Voir aussi

- 📄 **[Outils d’administration en ligne de commande : sauvegardes](cli_backup/index.md)** — Sauvegarder l’instance
