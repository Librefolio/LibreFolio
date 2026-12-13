# 🧩 Il tuo proxy, passo per passo {: #per-proxy }

=== "Nginx"

    1. **Nel file di configurazione di Nginx, nel blocco `location` che passa le richieste a LibreFolio**, aggiungi:

        ```nginx
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        ```

        LibreFolio sa che il browser usa HTTPS e riceve l'indirizzo del visitatore.

        Nello stesso blocco aggiungi anche:

        ```nginx
        proxy_read_timeout 150s;
        ```

        Nginx chiude, per impostazione predefinita, una connessione che resta in silenzio per 60 s. Un calcolo del
        Portfolio rebalancer invia una riga a ogni suo passo, al massimo a circa mezzo minuto di distanza, e dura al
        massimo 135 s su un server con una CPU: 150 s sono un margine, così il proxy non lo interrompe mai.

    2. **Nel `.env` di LibreFolio**, elenca Nginx così come LibreFolio lo vede (con Docker: il suo container o la
       sua rete Docker):

        ```bash
        FORWARDED_ALLOW_IPS=172.18.0.0/16
        ```

        Alternativa con un header di Nginx, solo se ogni richiesta passa da Nginx ([l'avviso sull'indirizzo del visitatore](visitor_address.md#client-address)):
        nel blocco `location` aggiungi `proxy_set_header X-Real-IP $remote_addr;`, nel `.env`
        `LIBREFOLIO_CLIENT_IP_HEADER=X-Real-IP`.

    3. Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.
       Poi esci e accedi di nuovo: il cookie di sessione è `Secure`.

=== "Caddy"

    Nulla da aggiungere alla configurazione di Caddy: invia da solo entrambi gli header.

    1. **Nel `.env` di LibreFolio**, elenca Caddy così come LibreFolio lo vede ([valore](visitor_address.md#client-address); con
       Docker, la sua rete Docker):

        ```bash
        FORWARDED_ALLOW_IPS=172.18.0.0/16
        ```

    2. Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.

=== "Traefik"

    Nulla da aggiungere alla configurazione di Traefik: invia da solo entrambi gli header.

    1. **Nel `.env` di LibreFolio**, elenca Traefik così come LibreFolio lo vede ([valore](visitor_address.md#client-address); con
       Docker, la sua rete Docker):

        ```bash
        FORWARDED_ALLOW_IPS=172.18.0.0/16
        ```

    2. Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.

=== "Tailscale Serve/Funnel"

    Nulla da aggiungere alla configurazione di Tailscale: Serve e Funnel scrivono da soli `X-Forwarded-For`, al
    posto di qualsiasi header inviato dal visitatore (l'indirizzo Tailscale del dispositivo, `100.x.y.z`; tramite
    Funnel, l'indirizzo del visitatore su Internet).

    Su HTTPS (predefinito di Serve, unica modalità di Funnel) anche
    `X-Forwarded-Proto: https`. Con `tailscale serve --http=…` nessuno dei due, giustamente: anche il browser usa
    HTTP in chiaro.

    | LibreFolio installato | Cosa fare |
    | --- | --- |
    | Sull'host, senza Docker, con `tailscale serve` o `tailscale funnel` sullo stesso server | Niente: le richieste provengono da `127.0.0.1`, di cui uvicorn si fida per impostazione predefinita. |
    | Con l'immagine Docker | Segui [Tailscale Serve e Funnel con Docker](tailscale_docker.md#tailscale). |

=== "Fly.io"

    Il proxy di Fly scrive l'indirizzo del visitatore in `Fly-Client-IP`: niente da configurare dal lato di Fly.

    1. **Nel `.env` di LibreFolio, o nell'ambiente del container**, solo se ogni richiesta passa dal proxy di Fly
       ([l'avviso sull'indirizzo del visitatore](visitor_address.md#client-address)):

        ```bash
        LIBREFOLIO_CLIENT_IP_HEADER=Fly-Client-IP
        ```

    2. Riavvia LibreFolio.

    Un altro proxy davanti a Fly.io, come Cloudflare: `Fly-Client-IP` contiene l'indirizzo di quel proxy, non quello
    del visitatore.
