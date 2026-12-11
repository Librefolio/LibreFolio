# 👤 Utente e permessi {: #user-and-permissions }

Il container parte come root solo per cedere tutta `LibreFolio-data/` all'utente LibreFolio, a ogni avvio; poi esegue il server come quell'utente **non-root**: sull'host i file appartengono al suo UID/GID.
`./dev.py docker exec` usa lo stesso UID/GID ([dettagli](commands.md#docker-exec)).

L'UID/GID viene dagli **argomenti di build** `UID` e `GID`, conservati nell'immagine come `LIBREFOLIO_UID` e `LIBREFOLIO_GID` e letti dall'entrypoint a ogni avvio.

| Immagine | UID/GID |
| --- | --- |
| Ufficiale su GHCR | `1000:1000`. Le due righe di `.env` qui sotto non hanno effetto. |
| `./dev.py docker build` | Gli id dell'utente che lo esegue, qualunque cosa dica `.env`. |
| `docker compose build` | `UID` e `GID` letti da `.env` (predefiniti `1000`). |

Per far corrispondere gli id all'utente host, o all'utente dedicato, che deve possedere i dati, **in `.env`**:

```bash
UID=1000
GID=1000
```

Hanno effetto solo quando `docker compose build` ricompila l'immagine: `.env` arriva al container anche tramite `env_file`, ma un riavvio non cambia gli id.

- Sull'**host**, `ls -l LibreFolio-data/` mostra utente e gruppo di quel UID/GID secondo `/etc/passwd` e `/etc/group` dell'host.
- **Dentro il container**, gli stessi file appaiono di solito come `librefolio:librefolio`: stesso UID/GID numerico, risolto con i `/etc/passwd` e `/etc/group` del container.

??? tip "Promemoria Linux: utenti, gruppi e ID"

    Tutti i comandi: sull'host.

    **Il tuo UID e GID:**

    ```bash
    id -u              # your user ID (e.g. 1000)
    id -g              # your primary group ID (e.g. 1000)
    id                 # full info: uid, gid, groups
    ```

    **UID/GID di un altro utente:**

    ```bash
    id -u username     # UID of 'username'
    id -g username     # primary GID of 'username'
    ```

    **Un nuovo gruppo:**

    ```bash
    sudo groupadd librefolio          # create group (auto-assigns GID)
    sudo groupadd -g 1500 librefolio  # create group with specific GID
    ```

    **Un nuovo utente:**

    ```bash
    # System user (no home, no login — ideal for services)
    sudo useradd --system --no-create-home --gid librefolio --shell /usr/sbin/nologin librefolio

    # Regular user with home directory
    sudo useradd -m -g librefolio librefolio
    ```

    **Gli id assegnati:**

    ```bash
    id librefolio
    # → uid=998(librefolio) gid=998(librefolio) groups=998(librefolio)
    ```

    **Il tuo utente in un gruppo:**

    ```bash
    sudo usermod -aG librefolio $USER
    newgrp librefolio    # activate in current session (or log out/in)
    ```

    **Verifica dell'appartenenza:**

    ```bash
    groups $USER         # list all groups for your user
    ```

    **Proprietà della directory dei dati:**

    ```bash
    sudo chown -R librefolio:librefolio ./LibreFolio-data
    ```

    Poi metti in `.env` l'UID/GID corrispondente e ricompila con `docker compose build`: a ogni avvio il container restituisce la directory all'UID/GID dell'immagine.
