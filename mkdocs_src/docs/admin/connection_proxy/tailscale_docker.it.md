# 🐳 Tailscale Serve e Funnel con Docker {: #tailscale }

Entrambe le configurazioni Tailscale di [Esporre in modo sicuro](../service_exposure.md) raggiungono il container di
LibreFolio attraverso Docker, quindi le loro richieste provengono dal gateway della rete Docker del container, come
`172.28.0.1`, di cui uvicorn non si fida ([Quando LibreFolio non si fida del tuo proxy](untrusted_proxy.md#untrusted-proxy)):

- **Sul server**: `tailscale serve --bg 6040` (l'indirizzo HTTPS del Livello 1) o `tailscale funnel --bg 6040`
  (Livello 3) passa le richieste a `http://127.0.0.1:6040`, e il proxy di Docker le consegna al container.
- **Nei [container sidecar](../service_exposure_funnel/multi_funnel/index.md#level-4-multi-funnel-with-docker-sidecars)** (Livello 4): socat
  le passa all'indirizzo LAN del server e alla porta pubblicata di LibreFolio.

**Procedura**, **sul server, da terminale, nella cartella che contiene `docker-compose.yml` e `.env`**:

1. **Trova il gateway** della rete Docker di LibreFolio:

    ```bash
    docker inspect --format '{{range .NetworkSettings.Networks}}{{.Gateway}}{{end}}' librefolio
    ```

    Stampa un indirizzo come `172.28.0.1`. `librefolio` è il nome che `docker-compose.yml` assegna al container
    (`container_name`).

    ??? tip "🔎 In alternativa, con `docker network inspect`"

        `docker network ls` elenca le reti; quella propria di un progetto Compose è `<project>_default`.
        `docker network inspect <network>` mostra lo stesso gateway sotto `IPAM` → `Config` → `Gateway`, accanto alla
        `Subnet` della rete.

2. **Verifica che le richieste di Tailscale provengano dal gateway.** Apri LibreFolio al suo indirizzo Tailscale, poi
   leggi le ultime righe del suo log:

    ```bash
    docker compose logs --tail 20 librefolio
    ```

    uvicorn registra ogni richiesta su una riga ([come leggerla](visitor_address.md#address-path)). Attraverso Tailscale,
    l'indirizzo è quello del gateway:

    ```text
    172.28.0.1:<port> - "GET … HTTP/1.1" 200 OK
    ```

3. **Nel `.env` di LibreFolio**, elenca il gateway in `FORWARDED_ALLOW_IPS`, con il tuo valore:

    ```bash
    FORWARDED_ALLOW_IPS=172.28.0.1
    ```

    Se `.env` imposta già la variabile, per un altro proxy, aggiungi il gateway alla fine del suo elenco, dopo una
    virgola.

    Per esempio, con un altro proxy sulla rete `172.18.0.0/16` e il gateway di Tailscale:

    ```bash
    FORWARDED_ALLOW_IPS=172.18.0.0/16,172.28.0.1
    ```

4. **Riavvia LibreFolio**, così che il suo container riceva il nuovo ambiente:

    ```bash
    docker compose up -d
    ```

5. **Controlla.** Apri di nuovo LibreFolio al suo indirizzo Tailscale, poi leggi il log come al passo 2:

    ```bash
    docker compose logs --tail 20 librefolio
    ```

    Le righe delle tue richieste mostrano ora l'indirizzo del dispositivo (tramite Funnel, l'indirizzo pubblico del
    visitatore), seguito dalla porta `0`:

    ```text
    100.x.y.z:0 - "GET … HTTP/1.1" 200 OK
    ```

    L'avviso di `platform.client_address` smette di ripresentarsi; ma dopo il riavvio legge `ok` in ogni caso, quindi
    la riga del log è la prova reale.

**Quale valore mettere in `FORWARDED_ALLOW_IPS`.**

| Valore | Pro | Contro |
| --- | --- | --- |
| Il gateway esatto, come `172.28.0.1` | La scelta più restrittiva. | Compose può assegnare alla rete un'altra subnet quando la ricrea (`docker compose down`, poi `docker compose up -d`): controlla di nuovo il gateway dopo un cambiamento del genere. |
| `172.16.0.0/12` | Sopravvive a quel cambiamento: copre ogni rete Docker da `172.16` a `172.31`. | Si fida di ogni rete Docker sul server. Non copre le reti `192.168.x.x` che Docker assegna una volta esaurite quelle. |

!!! warning "⚠️ Il gateway non è solo Tailscale"

    È anche l'indirizzo di ogni connessione effettuata sul server stesso attraverso la porta pubblicata, e dei
    visitatori IPv6 che il proxy di Docker trasmette ([Limiti](../connection_checks.md#limits)).
    Fidarsi di esso consente loro di scegliere l'indirizzo conteggiato ai fini dei limiti.

    Raggiungi LibreFolio **solo** tramite `tailscale serve` o `tailscale funnel` sul server?
    Pubblica la porta solo sul loopback, così che nulla al di fuori del server possa raggiungerla.
    **Nel `docker-compose.yml`, sotto `ports:`**, cambia:

    ```yaml
    - "${PORT:-6040}:6040"
    ```

    in:

    ```yaml
    - "127.0.0.1:${PORT:-6040}:6040"
    ```

    Poi esegui `docker compose up -d`.

    Non con il Livello 4, né con gli indirizzi HTTP in chiaro dei Livelli 1 e 2: raggiungono la porta tramite
    l'indirizzo LAN o Tailscale del server.
