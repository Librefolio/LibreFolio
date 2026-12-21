# 🛠️ Commandes CLI {: #cli-commands }

**Où : racine d’une copie du dépôt.** `dev.py` encapsule les opérations Docker :

```bash
./dev.py docker build          # Build image (auto-builds frontend + docs)
./dev.py docker build --light  # Light variant: no documentation screenshots (tagged *-light)
./dev.py docker build --no-cache  # Full rebuild without Docker cache
./dev.py docker rebuild        # Build → stop → restart (one-step deploy)
./dev.py docker up             # Start containers
./dev.py docker down           # Stop containers
./dev.py docker logs -f        # Follow container logs
./dev.py docker status         # Show container status
./dev.py docker exec <cmd>     # Run a dev.py command inside the container
```

**Sans copie du dépôt**, dans le dossier de `docker-compose.yml`, le travail au quotidien :

| Action | Commande |
| --- | --- |
| Démarrer | `docker compose up -d` |
| Arrêter | `docker compose down` |
| Suivre le journal | `docker compose logs -f` |
| État du conteneur | `docker compose ps` |

Variantes de l’image :

- `--light` construit l’image sans les captures d’écran de la documentation, qui se chargent alors depuis le site en ligne ([Variantes d’image](../../user/installation.md#image-variants-full-and-light)).
- Tags locaux : `librefolio:<version>` et `librefolio:latest` pour l’image complète, `librefolio:<version>-light` et `librefolio:latest-light` pour la légère ; `<version>` est la version git de la copie du dépôt. Sur le registre, en revanche, `latest` est la variante légère et `latest-light` n’existe pas.
- Pour exécuter votre construction légère avec le fichier Compose du dépôt, **dans `.env`** : `LIBREFOLIO_IMAGE=librefolio:latest-light`.

??? warning "🧱 Quand `./dev.py docker build` s’arrête"

    **Une ressource ne peut pas être téléchargée.** La construction met en cache des ressources externes (la police Noto Color Emoji pour les drapeaux sous Windows, MathJax pour les formules, Mermaid pour les diagrammes) afin que l’image fonctionne hors ligne. Si l’une manque et qu’il n’y a pas de copie en cache, la construction s’arrête :

    ```text
    ❌ Resource cache incomplete — the build would ship without these:
       - noto-color-emoji: ...
    ```

    L’image du bouton *Buy Me a Coffee* est facultative : sans elle, la construction continue et le bouton reste un lien de texte.

    La **première construction exige Internet** (ou un cache préchauffé). Une fois le réseau rétabli, relancez la construction ; `./dev.py cache js` actualise le cache à la main (`--force` retélécharge tout).

    **Le frontend est une construction de débogage.** L’image doit contenir la construction de production de l’application web.

    `./dev.py docker build` reconstruit `frontend/build/` en production quand la dernière construction était une construction de débogage (`./dev.py server --test`, `./dev.py server --debug`, lanceur de tests), quand les sources ont changé ou quand elle n’a pas été construite pour cette version ([détails](../../developer/dev_workflow.md#docker-build-steps)).

    `docker build` ou `docker compose build` sautent cette étape : avec `frontend/build/` en débogage ou instrumenté pour la couverture, la construction s’arrête :

    ```text
    ERROR: /build is not a production frontend build: it is a debug build (.build-debug = 1)
    Rebuild it with './dev.py front build', then build the image again.
    ```

    Exécutez `./dev.py front build`, puis reconstruisez l’image ; ou construisez avec `./dev.py docker build`.

??? tip "🖼️ Construire une image complète avec les captures d’écran de la documentation"

    Une image complète ne contient les captures d’écran que si elles ont été générées, et la documentation reconstruite avec elles, **avant** la construction : sinon, une image complète locale et une légère sont identiques, au tag près. Dans la copie du dépôt :

    ```bash
    ./dev.py mkdocs gallery   # generate the screenshots
    ./dev.py mkdocs build     # rebuild the documentation with the screenshots
    ./dev.py docker build     # build the full image; it rebuilds for production the debug frontend the gallery leaves
    ```

    `./dev.py mkdocs gallery` exige un environnement complet (`pipenv`) et les navigateurs Playwright. Il démarre son propre serveur de test et remplit la base de données de test (`--no-populate` saute le remplissage). Il prend quelques minutes.

---

## 📡 `docker exec` — Exécuter des commandes dans le conteneur {: #docker-exec }

**Où : depuis la copie du dépôt ; la commande s’exécute dans le conteneur en cours d’exécution**, sous l’utilisateur du serveur : le `LIBREFOLIO_UID:LIBREFOLIO_GID` numérique de l’image ([Utilisateur et permissions](permissions.md#user-and-permissions)), pas root. Les fichiers créés dans `LibreFolio-data/` appartiennent tout de suite à cet utilisateur. Par exemple :

```bash
./dev.py docker exec user create admin admin@example.com Pass123!
./dev.py docker exec user list
```

**Sans copie du dépôt**, dans le dossier de `docker-compose.yml`, `./dev.py docker exec user list` revient à cette ligne (`gosu`, aussi utilisé par l’entrypoint, passe aux identifiants de l’image avant le démarrage de `dev.py`) :

```bash
docker compose exec librefolio sh -c 'exec gosu "${LIBREFOLIO_UID:-1000}:${LIBREFOLIO_GID:-1000}" python dev.py "$@"' sh user list
```

Un simple `docker compose exec librefolio python dev.py <cmd>` démarre en root, tout comme `python dev.py <cmd>` saisi dans un shell du conteneur ou d’une machine Fly (`fly ssh console`). `dev.py` bascule alors tout seul : avant toute chose, il relance la même commande via `gosu` sous l’identité du propriétaire du répertoire de données (`LIBREFOLIO_DATA_DIR`). Ce qu’il crée dans `LibreFolio-data/` appartient à l’utilisateur du serveur.

`dev.py backup` bascule plus tard, tout seul : il lit d’abord en root les fichiers donnés avec `--password-file` et `--instance-key-file`, si bien qu’un secret lisible seulement par root fonctionne, puis il continue en tant que propriétaire du répertoire de données ([Sauvegarde sécurisée](../cli_backup/secure.md#backup-secure)).

`LIBREFOLIO_ALLOW_ROOT=1` garde root volontairement ; c’est désactivé par défaut. Définissez-le pour une seule commande, par ex. `docker compose exec -e LIBREFOLIO_ALLOW_ROOT=1 librefolio python dev.py <cmd>` : ce que cette commande crée appartient à root jusqu’au prochain démarrage, quand l’entrypoint rend le répertoire à l’utilisateur de l’image.

| Commande | Dans l’image |
| --- | --- |
| `user`, `db`, `info`, `backup` | Elles fonctionnent ([Sauvegarder avec Docker](../cli_backup/docker.md#backup-docker)) |
| `test`, `i18n`, `mkdocs translate`, `mkdocs translate-validate` | Listées, mais elles répondent seulement qu’elles ne sont *pas disponibles dans cette installation* : l’image contient l’application, pas l’arborescence de développement |
| `./dev.py docker exec test db populate` | La même réponse *non disponible* que toute commande `test` |
| `./dev.py docker exec server --test` | S’arrête avec `Frontend build failed. Server not started.` : le mode test reconstruit l’application web en débogage, ce qui exige Node.js et les sources ; l’image n’a que la construction de production, sans Node.js. Comme `./dev.py mkdocs gallery`, il relève d’une copie de développement du dépôt |

---

## 🔁 Les migrations de base de données ne demandent aucune commande {: #database-migrations }

Le serveur applique celles en attente à chaque démarrage : après `docker compose pull` et `docker compose up -d`, il n’y a rien d’autre à faire. `docker compose restart librefolio` les relance après un échec.

N’utilisez pas `./dev.py docker exec db upgrade` : `db upgrade` exige le serveur arrêté, et dans le conteneur le serveur est le processus principal, toujours en cours d’exécution.

??? info "Données d’une version antérieure"

    Une base de données avec deux comptes dont les adresses e-mail ne diffèrent que par les majuscules arrête la mise à niveau, et un redémarrage n’y change rien. Donnez d’abord une autre adresse à l’un d’eux : [Deux comptes avec la même adresse e-mail](../cli_tools/email_case_conflict.md#email-case-conflict).

---

## 🧪 Mode test {: #test-mode }

L’image n’a pas de mode test : elle écoute uniquement sur `6040`, le serveur de production, et les deux fichiers Compose ne publient que ce port.

Le serveur de test (`./dev.py server --test`, port `6041` par défaut) est un outil de développeur : **sur l’hôte, depuis une copie des sources**. Sa base de données, `backend/data/test/sqlite/app.db` par défaut, est distincte de `LibreFolio-data/` ; `./dev.py test db populate --force` la supprime et la recrée avec des données fictives.

Comment le démarrer, et pourquoi il ne démarre pas dans le conteneur : [Flux de travail du développeur](../../developer/dev_workflow.md#docker-test-mode).
