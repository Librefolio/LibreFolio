# 🖥️ Démarrer le serveur {: #start-the-server }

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

- ⏳ Au premier démarrage, ou lorsqu’elles sont obsolètes, le serveur construit l’interface web et cette documentation : cela prend quelques minutes. Si l’interface ne se construit pas, le serveur ne démarre pas.
- 🔑 Un redémarrage déconnecte tout le monde, sauf si `JWT_SECRET` est défini dans `.env` ([Configuration](../configuration/index.md)).
- ⏹️ Ctrl+C arrête proprement le serveur : `dev.py` lui accorde le [délai d’arrêt](../configuration_security/shutdown.md#shutdown) plus 2 secondes (10 secondes par défaut), puis le termine ; un second Ctrl+C le termine immédiatement. Un SIGTERM envoyé à `dev.py` seul, par un superviseur de processus par exemple, bénéficie de la même attente : `dev.py` le transmet au serveur.

---

## ⚙️ Options {: #server-options }

### `--workers N`, `-w` {: #server-workers }

Davantage de workers servent davantage de requêtes à la fois : utilisez-les sur toute machine disposant de plus d’un CPU. `auto` (ou `0`) démarre $\max(1,\ 2\,(n-1))$ workers sur $n$ CPU.

**Par défaut**: `1`

### `--port PORT`, `-p` {: #server-port }

Le port sur lequel le serveur écoute.

**Par défaut**: `PORT` de `.env`, sinon `6040` ([`PORT`](../configuration/server.md#port))

### `--force`, `-f` {: #server-force }

Tue ce qui occupe déjà le port, puis démarre.

**Par défaut**: non

### `--host HOST` {: #server-host }

L’adresse d’écoute.

**Par défaut**: `HOST` de l’environnement ou de `.env`, sinon `0.0.0.0`

### `--data-dir PATH` {: #server-data-dir }

Un autre répertoire de données, pour cette exécution seulement.

**Par défaut**: [`LIBREFOLIO_DATA_DIR`](../configuration/server.md#librefolio-data-dir)

### `--no-scheduler` {: #server-no-scheduler }

Démarre sans les synchronisations planifiées des prix et des taux de change.

**Par défaut**: non : les synchronisations s’exécutent

### `--rebuild`, `-r` {: #server-rebuild }

Reconstruit l’interface web même lorsqu’elle semble à jour.

**Par défaut**: non

### `--debug`, `-d` {: #server-debug }

Journaux `DEBUG`, une construction de débogage de l’interface web et les pages de documentation de l’API (`/api/v1/docs`, `/api/v1/redoc`).

**Par défaut**: non

`--test`, `--coverage` et `--no-reload` sont des options de développement : `pipenv run ./dev.py server --help` les liste toutes.
