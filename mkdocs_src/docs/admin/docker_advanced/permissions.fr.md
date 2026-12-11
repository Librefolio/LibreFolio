# 👤 Utilisateur et permissions {: #user-and-permissions }

Le conteneur démarre en root uniquement pour confier tout `LibreFolio-data/` à l’utilisateur LibreFolio, à chaque démarrage ; il exécute ensuite le serveur sous cet utilisateur **non root** : sur l’hôte, les fichiers appartiennent à son UID/GID.
`./dev.py docker exec` utilise les mêmes UID/GID ([détails](commands.md#docker-exec)).

L’UID/GID vient des **arguments de construction** `UID` et `GID`, conservés dans l’image sous les noms `LIBREFOLIO_UID` et `LIBREFOLIO_GID` et lus par l’entrypoint à chaque démarrage.

| Image | UID/GID |
| --- | --- |
| Officielle sur GHCR | `1000:1000`. Les deux lignes `.env` ci-dessous n’ont aucun effet. |
| `./dev.py docker build` | Les identifiants de l’utilisateur qui l’exécute, quoi que dise `.env`. |
| `docker compose build` | `UID` et `GID` lus dans `.env` (par défaut `1000`). |

Pour faire correspondre les identifiants à l’utilisateur de l’hôte, ou à l’utilisateur dédié, qui doit posséder les données, **dans `.env`** :

```bash
UID=1000
GID=1000
```

Ils ne prennent effet que lorsque `docker compose build` reconstruit l’image : `.env` arrive aussi dans le conteneur par `env_file`, mais un redémarrage ne change pas les identifiants.

- Sur l’**hôte**, `ls -l LibreFolio-data/` montre l’utilisateur et le groupe de cet UID/GID d’après le `/etc/passwd` et le `/etc/group` de l’hôte.
- **Dans le conteneur**, les mêmes fichiers apparaissent généralement comme `librefolio:librefolio` : le même UID/GID numérique, résolu avec le `/etc/passwd` et le `/etc/group` du conteneur.

??? tip "Rappel Linux : utilisateurs, groupes et identifiants"

    Toutes les commandes : sur l’hôte.

    **Votre UID et votre GID :**

    ```bash
    id -u              # your user ID (e.g. 1000)
    id -g              # your primary group ID (e.g. 1000)
    id                 # full info: uid, gid, groups
    ```

    **UID/GID d’un autre utilisateur :**

    ```bash
    id -u username     # UID of 'username'
    id -g username     # primary GID of 'username'
    ```

    **Un nouveau groupe :**

    ```bash
    sudo groupadd librefolio          # create group (auto-assigns GID)
    sudo groupadd -g 1500 librefolio  # create group with specific GID
    ```

    **Un nouvel utilisateur :**

    ```bash
    # System user (no home, no login — ideal for services)
    sudo useradd --system --no-create-home --gid librefolio --shell /usr/sbin/nologin librefolio

    # Regular user with home directory
    sudo useradd -m -g librefolio librefolio
    ```

    **Les identifiants attribués :**

    ```bash
    id librefolio
    # → uid=998(librefolio) gid=998(librefolio) groups=998(librefolio)
    ```

    **Votre utilisateur dans un groupe :**

    ```bash
    sudo usermod -aG librefolio $USER
    newgrp librefolio    # activate in current session (or log out/in)
    ```

    **Vérifier l’appartenance :**

    ```bash
    groups $USER         # list all groups for your user
    ```

    **Propriété du répertoire de données :**

    ```bash
    sudo chown -R librefolio:librefolio ./LibreFolio-data
    ```

    Mettez ensuite l’UID/GID correspondant dans `.env` et reconstruisez avec `docker compose build` : à chaque démarrage, le conteneur confie le répertoire à l’UID/GID de l’image.
