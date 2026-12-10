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

- 🧮 Davantage de workers servent davantage de requêtes à la fois : utilisez-les sur toute machine disposant de plus d’un CPU. `auto` démarre $\max(1,\ 2\,(n-1))$ workers sur $n$ CPU.
- ⏳ Au premier démarrage, ou lorsqu’elles sont obsolètes, le serveur construit l’interface web et cette documentation : cela prend quelques minutes. Si l’interface ne se construit pas, le serveur ne démarre pas.
- 🔑 Un redémarrage déconnecte tout le monde, sauf si `JWT_SECRET` est défini dans `.env` ([Configuration](../configuration/index.md)).
- ⏹️ Ctrl+C arrête proprement le serveur : `dev.py` lui accorde le [délai d’arrêt](../configuration_security/shutdown.md#shutdown) plus 2 secondes (10 secondes par défaut), puis le termine ; un second Ctrl+C le termine immédiatement. Un SIGTERM envoyé à `dev.py` seul, par un superviseur de processus par exemple, bénéficie de la même attente : `dev.py` le transmet au serveur.

??? note "⚙️ Autres options du serveur — rarement nécessaires"

    | Option | Ce qu’elle fait |
    | --- | --- |
    | `--host HOST` | Adresse d’écoute (par défaut : `HOST` de l’environnement ou de `.env`, sinon `0.0.0.0`) |
    | `--data-dir PATH` | Un autre répertoire de données pour cette exécution, au lieu de `LIBREFOLIO_DATA_DIR` |
    | `--no-scheduler` | Démarre sans les synchronisations planifiées des prix et des taux de change |
    | `--rebuild`, `-r` | Reconstruit l’interface web même lorsqu’elle semble à jour |
    | `--debug`, `-d` | Journaux `DEBUG`, une construction de débogage de l’interface web et des pages de documentation de l’API (`/api/v1/docs`, `/api/v1/redoc`), sinon désactivé |

    Formes courtes : `-w` pour `--workers`, `-p` pour `--port`, `-f` pour `--force`. `--test`, `--coverage` et `--no-reload` sont des options de développement : `pipenv run ./dev.py server --help` les liste toutes.
