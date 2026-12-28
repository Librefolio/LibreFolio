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
        massimo 136 s su un server con una CPU: 150 s sono un margine, così il proxy non lo interrompe mai. Un AI Export che
        aspetta il suo turno può restare in silenzio fino a 90 s.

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

---

## 🔒 Tieni il browser su HTTPS (HSTS) {: #hsts }

L'header `Strict-Transport-Security` dice al browser di usare solo HTTPS per il tuo nome host.
LibreFolio non lo invia: impostalo sul proxy che termina l'HTTPS. Lo consigliamo.

1. Controlla che LibreFolio funzioni già su HTTPS.
2. Aggiungi l'header con un valore breve da provare, `max-age=300` (cinque minuti).
3. Quando tutto va bene, alzalo a `max-age=31536000` (un anno). Non aggiungere `includeSubDomains` né `preload`.

!!! warning "Vale per il nome host, non per una porta o un servizio"

    Il browser forza l'HTTPS su tutto ciò che sta sotto quel nome: ogni altro servizio offerto lì in HTTP semplice, e
    lo stesso `http://<name>:6040`, smettono di rispondere. Non vale per un indirizzo IP nudo.

    Il browser ricorda l'header per `max-age`. Per annullarlo, servi `max-age=0` su HTTPS finché i browser non
    sono tornati a visitare il sito.

Le righe qui sotto portano il valore di un anno.

=== "Nginx"

    **Nel blocco `server` HTTPS** del file di configurazione di Nginx, aggiungi:

    ```nginx
    add_header Strict-Transport-Security "max-age=31536000" always;
    ```

    Un `add_header` dentro un blocco `location` sostituisce quelli ereditati da `server`. Se il tuo blocco `location`
    ne ha uno, ripeti questa riga anche lì.

=== "Caddy"

    **Nel blocco del sito di LibreFolio** del `Caddyfile`, aggiungi:

    ```caddy
    header Strict-Transport-Security "max-age=31536000"
    ```

=== "Traefik"

    **Nelle label Docker di LibreFolio**, crea un middleware di header e collegalo al router di LibreFolio:

    ```yaml
    labels:
      - "traefik.http.middlewares.librefolio-hsts.headers.stsSeconds=31536000"
      - "traefik.http.routers.librefolio.middlewares=librefolio-hsts"
    ```

    Sostituisci `librefolio` nella seconda riga con il nome del tuo router. Se il router ha già dei middleware, elencali
    tutti lì, separati da virgole.

    Prova prima `stsSeconds=300`. La documentazione di Traefik non dice come inviare `max-age=0`: per annullare, conta
    sull'attesa che scada il `max-age` che i browser hanno già.

=== "Tailscale Serve/Funnel"

    La documentazione di Tailscale non offre alcuna impostazione per gli header di risposta: qui non c'è nulla da configurare.

=== "Fly.io"

    **In `fly.toml`**, aggiungi:

    ```toml
    [http_service.http_options.response.headers]
      Strict-Transport-Security = "max-age=31536000"
    ```
