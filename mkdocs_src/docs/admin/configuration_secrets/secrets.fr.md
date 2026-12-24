# 🔐 Secrets {: #secrets }

**Où** : dans le fichier `.env` de LibreFolio, ou dans l'environnement du conteneur (bloc `environment:` de `docker-compose.yml`). Chaque secret peut aussi être lu depuis un fichier, avec sa variable `_FILE` ([Secrets dans des fichiers](#secret-files)). Traitez-les avec autant de discrétion que la base de données.

| Secret | Depuis un fichier | Ce que c'est |
| --- | --- | --- |
| `JWT_SECRET` | `JWT_SECRET_FILE` | La clé qui signe les sessions de connexion, dans les [options principales](../configuration/index.md). |
| `LIBREFOLIO_INSTANCE_KEY` | `LIBREFOLIO_INSTANCE_KEY_FILE` | La [clé d'instance](instance_key.md#instance-key). Non définie : LibreFolio en crée une dans le répertoire de données. |
| `LIBREFOLIO_WEB_LINK_FINDER_API_KEY` | `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` | La clé d'un service de recherche payant, pour le moteur `apikey` de la [recherche web](../configuration_accounts/web_search.md#optional-web-search-for-new-assets). |
| `LIBREFOLIO_SMTP_PASSWORD` | `LIBREFOLIO_SMTP_PASSWORD_FILE` | Le mot de passe du serveur SMTP qui envoie les e-mails de LibreFolio : [E-mail](../email/index.md). |
| `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` | `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` | Le jeton du lien de configuration de l'administrateur initial : [L'administrateur initial](../configuration_accounts/initial_admin.md#initial-admin). |
| `LIBREFOLIO_OIDC_CLIENT_SECRET` | `LIBREFOLIO_OIDC_CLIENT_SECRET_FILE` | Le secret du client de LibreFolio chez votre fournisseur de connexion : [SSO](../configuration_accounts/sso.md#librefolio-oidc-client-secret). |

Un plugin peut avoir ses propres secrets, comme la clé API d'une source de données payante : [Paramètres des plugins](plugin_settings.md#plugin-settings).

---

## 📄 Secrets dans des fichiers {: #secret-files }

Ajoutez `_FILE` au nom du secret et indiquez le chemin d'un fichier qui le contient, par exemple `/run/secrets/jwt_secret`. C'est ainsi que Docker et Kubernetes transmettent leurs secrets : le secret reste hors du fichier `.env` et hors de l'environnement du conteneur.

Règles du fichier :

- Le secret est le texte du fichier, sans les sauts de ligne à sa fin ni la marque d'ordre des octets que certains éditeurs Windows placent à son début. Tout autre espace compte, au début comme à la fin.
- Un chemin relatif part du dossier du projet.
- Un secret, ou sa variable `_FILE`, qui est vide ou ne contient que des espaces est considéré comme non défini : un espace parasite n'est jamais utilisé comme clé.
- Définissez l'un des deux. Les deux définis : la variable elle-même l'emporte, le fichier est ignoré et le journal de démarrage contient un [avertissement](../configuration_security/startup_checks.md#startup-checks).
- `.env` fonctionne aussi bien avec `./dev.py` qu'avec Docker Compose (`env_file: .env`) : les deux placent ses valeurs dans l'environnement, où LibreFolio les lit.

Si le fichier ne fournit pas le secret :

| Variable | Quand elle est lue | Si le fichier ne fournit pas le secret |
| --- | --- | --- |
| `JWT_SECRET_FILE`, `LIBREFOLIO_INSTANCE_KEY_FILE`, `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` | au démarrage | **Le serveur s'arrête au démarrage.** L'erreur nomme la variable et le chemin, jamais le secret. Cela couvre un fichier manquant, illisible, vide ou ne contenant que des blancs (uniquement des espaces et des sauts de ligne), qui n'est pas du texte UTF-8 ou qui dépasse 64 Kio. |
| `LIBREFOLIO_OIDC_CLIENT_SECRET_FILE` | au démarrage, uniquement lorsque `LIBREFOLIO_OIDC_ISSUER` est défini | **Le serveur s'arrête au démarrage**, comme ci-dessus. |
| `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` | uniquement lorsqu'une recherche utilise le moteur `apikey` | Le serveur ne s'arrête pas : la recherche continue sans la recherche web, avec un avertissement dans le journal (`web_link_finder: …; disabling`) ; la recherche propre aux fournisseurs continue de fonctionner. |
| `LIBREFOLIO_SMTP_PASSWORD_FILE` | uniquement lorsque `LIBREFOLIO_SMTP_HOST` est défini | Le serveur ne s'arrête pas : l'e-mail reste désactivé, avec une erreur dans le journal (`Email configuration cannot be used: email stays off`). |

??? example "🐳 Un secret Docker avec Docker Compose"

    1. **Depuis un terminal, dans le dossier de `docker-compose.yml`**, enregistrez une nouvelle clé dans un fichier :

        ```bash
        python3 -c "import secrets; print(secrets.token_urlsafe(64))" > jwt_secret.txt
        ```

        Vous obtenez `jwt_secret.txt` à côté de `docker-compose.yml`.

    2. **Depuis un terminal**, rendez le fichier lisible par l'utilisateur de l'image, `1000:1000` pour l'image officielle ([Docker avancé](../docker_advanced/index.md)) :

        ```bash
        sudo chown 1000:1000 jwt_secret.txt
        sudo chmod 600 jwt_secret.txt
        ```

        Compose monte le fichier dans le conteneur tel qu'il est sur l'hôte, propriétaire et permissions compris : si l'utilisateur de l'image ne peut pas le lire, le serveur s'arrête au démarrage avec le message `cannot be read` pour ce fichier.

    3. **Dans `docker-compose.yml`**, ajoutez les lignes marquées et laissez le reste du service tel quel :

        ```yaml
        services:
          librefolio:
            environment:
              - LIBREFOLIO_DATA_DIR=/app/backend/data/prod-docker
              - HOST=0.0.0.0
              - JWT_SECRET_FILE=/run/secrets/jwt_secret  # added
            secrets:                                     # added
              - jwt_secret                               # added
        secrets:                                         # added
          jwt_secret:                                    # added
            file: ./jwt_secret.txt                       # added
        ```

    4. **Dans `.env`**, si une ligne donne une valeur à `JWT_SECRET`, supprimez-la : elle l'emporterait sur le fichier. Une ligne `JWT_SECRET=` vide ne pose pas de problème.

    5. Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

    Les fichiers désignés par `LIBREFOLIO_INSTANCE_KEY_FILE`, `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` et `LIBREFOLIO_SMTP_PASSWORD_FILE` sont montés de la même manière ; ce que fait chaque variable lorsque le fichier ne fournit pas le secret : le tableau dans [Secrets dans des fichiers](#secret-files).
