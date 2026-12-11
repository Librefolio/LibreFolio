# 👤 Usuario y permisos {: #user-and-permissions }

El contenedor arranca como root solo para entregar todo `LibreFolio-data/` al usuario de LibreFolio, en cada arranque; luego ejecuta el servidor como ese usuario **sin privilegios de root**: en el host, los archivos pertenecen a su UID/GID.
`./dev.py docker exec` usa los mismos UID/GID ([detalles](commands.md#docker-exec)).

El UID/GID procede de los **argumentos de compilación** `UID` y `GID`, que se guardan en la imagen como `LIBREFOLIO_UID` y `LIBREFOLIO_GID` y que el entrypoint lee en cada arranque.

| Imagen | UID/GID |
| --- | --- |
| Oficial de GHCR | `1000:1000`. Las dos líneas de `.env` de más abajo no tienen efecto. |
| `./dev.py docker build` | Los ids del usuario que lo ejecuta, diga lo que diga `.env`. |
| `docker compose build` | `UID` y `GID` leídos de `.env` (por defecto `1000`). |

Para hacer coincidir los ids con el usuario del host, o con el usuario dedicado, que debe ser el propietario de los datos, **en `.env`**:

```bash
UID=1000
GID=1000
```

Solo surten efecto cuando `docker compose build` vuelve a compilar la imagen: `.env` también llega al contenedor mediante `env_file`, pero un reinicio no cambia los ids.

- En el **host**, `ls -l LibreFolio-data/` muestra el usuario y el grupo de ese UID/GID según el `/etc/passwd` y el `/etc/group` del host.
- **Dentro del contenedor**, los mismos archivos suelen aparecer como `librefolio:librefolio`: el mismo UID/GID numérico, resuelto con el `/etc/passwd` y el `/etc/group` del contenedor.

??? tip "Recordatorio de Linux: usuarios, grupos e ids"

    Todos los comandos: en el host.

    **Tu UID y GID:**

    ```bash
    id -u              # your user ID (e.g. 1000)
    id -g              # your primary group ID (e.g. 1000)
    id                 # full info: uid, gid, groups
    ```

    **UID/GID de otro usuario:**

    ```bash
    id -u username     # UID of 'username'
    id -g username     # primary GID of 'username'
    ```

    **Un grupo nuevo:**

    ```bash
    sudo groupadd librefolio          # create group (auto-assigns GID)
    sudo groupadd -g 1500 librefolio  # create group with specific GID
    ```

    **Un usuario nuevo:**

    ```bash
    # System user (no home, no login — ideal for services)
    sudo useradd --system --no-create-home --gid librefolio --shell /usr/sbin/nologin librefolio

    # Regular user with home directory
    sudo useradd -m -g librefolio librefolio
    ```

    **Los ids asignados:**

    ```bash
    id librefolio
    # → uid=998(librefolio) gid=998(librefolio) groups=998(librefolio)
    ```

    **Tu usuario en un grupo:**

    ```bash
    sudo usermod -aG librefolio $USER
    newgrp librefolio    # activate in current session (or log out/in)
    ```

    **Comprobar la pertenencia:**

    ```bash
    groups $USER         # list all groups for your user
    ```

    **Propiedad del directorio de datos:**

    ```bash
    sudo chown -R librefolio:librefolio ./LibreFolio-data
    ```

    Luego pon el UID/GID correspondiente en `.env` y vuelve a compilar con `docker compose build`: en cada arranque el contenedor devuelve el directorio al UID/GID de la imagen.
