# 👤 User and Permissions {: #user-and-permissions }

The container starts as root only to hand all of `LibreFolio-data/` over to the LibreFolio user, at every start; then it runs the server as that **non-root** user: on the host the files belong to its UID/GID.
`./dev.py docker exec` uses the same UID/GID ([details](commands.md#docker-exec)).

The UID/GID comes from the **build arguments** `UID` and `GID`, kept in the image as `LIBREFOLIO_UID` and `LIBREFOLIO_GID` and read by the entrypoint at every start.

| Image | UID/GID |
| --- | --- |
| Official on GHCR | `1000:1000`. The two `.env` lines below have no effect. |
| `./dev.py docker build` | The ids of the user who runs it, whatever `.env` says. |
| `docker compose build` | `UID` and `GID` read from `.env` (default `1000`). |

To match the ids to the host user, or the dedicated user, that must own the data, **in `.env`**:

```bash
UID=1000
GID=1000
```

They take effect only when `docker compose build` rebuilds the image: `.env` also reaches the container through `env_file`, but a restart does not change the ids.

- On the **host**, `ls -l LibreFolio-data/` shows the user and group of that UID/GID according to the host's `/etc/passwd` and `/etc/group`.
- **Inside the container**, the same files usually show as `librefolio:librefolio`: the same numeric UID/GID, resolved with the container's `/etc/passwd` and `/etc/group`.

??? tip "Linux reminder: users, groups and IDs"

    All commands: on the host.

    **Your UID and GID:**

    ```bash
    id -u              # your user ID (e.g. 1000)
    id -g              # your primary group ID (e.g. 1000)
    id                 # full info: uid, gid, groups
    ```

    **UID/GID of another user:**

    ```bash
    id -u username     # UID of 'username'
    id -g username     # primary GID of 'username'
    ```

    **A new group:**

    ```bash
    sudo groupadd librefolio          # create group (auto-assigns GID)
    sudo groupadd -g 1500 librefolio  # create group with specific GID
    ```

    **A new user:**

    ```bash
    # System user (no home, no login — ideal for services)
    sudo useradd --system --no-create-home --gid librefolio --shell /usr/sbin/nologin librefolio

    # Regular user with home directory
    sudo useradd -m -g librefolio librefolio
    ```

    **The assigned ids:**

    ```bash
    id librefolio
    # → uid=998(librefolio) gid=998(librefolio) groups=998(librefolio)
    ```

    **Your user in a group:**

    ```bash
    sudo usermod -aG librefolio $USER
    newgrp librefolio    # activate in current session (or log out/in)
    ```

    **Checking membership:**

    ```bash
    groups $USER         # list all groups for your user
    ```

    **Ownership of the data directory:**

    ```bash
    sudo chown -R librefolio:librefolio ./LibreFolio-data
    ```

    Then put the matching UID/GID in `.env` and rebuild with `docker compose build`: at every start the container hands the directory back to the image's UID/GID.
