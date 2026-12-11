# 🕵️ Quando LibreFolio non si fida del tuo proxy {: #untrusted-proxy }

Succede quando il proxy è su un **indirizzo locale** (`loopback`, `lan` o `vpn` in
[La vista del server](../connection_checks.md#server-view), come `172.18.0.2` su una rete Docker) e LibreFolio non
apprende l'indirizzo del visitatore né tramite `FORWARDED_ALLOW_IPS` né tramite `LIBREFOLIO_CLIENT_IP_HEADER`.

Non riesce a distinguere i visitatori dietro il proxy: i limiti per indirizzo del visitatore escludono quelle
richieste, così un solo visitatore non può bloccare tutti; i limiti per account o per indirizzo email continuano a
conteggiarle.

**Come te ne accorgi**

- **Nel log**, un avviso per ogni processo del server, la prima volta che una richiesta del genere incontra un limite
  per indirizzo del visitatore:

    ```text
    Requests come through a reverse proxy that LibreFolio does not trust: the limits per client address skip them. List the proxy in FORWARDED_ALLOW_IPS, or name the header it sets in LIBREFOLIO_CLIENT_IP_HEADER
    ```

    Con i nomi degli header in `headers`, come `X-Forwarded-For, X-Real-IP`; mai un indirizzo.

- **Nei controlli di sicurezza**, come avviso di `platform.client_address`.
  Il controllo indica ciò che il server ha incontrato dal suo ultimo avvio: dopo un riavvio legge `ok` finché non si
  ripresenta una richiesta del genere. Perciò non compare mai tra i
  [controlli all'avvio](../configuration_security/startup_checks.md#startup-checks).

**Come risolvere.** Nel `.env` di LibreFolio, `FORWARDED_ALLOW_IPS` se il proxy inoltra `X-Forwarded-For`,
`LIBREFOLIO_CLIENT_IP_HEADER` se imposta un header tutto suo e ogni richiesta lo attraversa: valori e riavvio in
[L'indirizzo del visitatore](visitor_address.md#client-address), passi nella [scheda del tuo proxy](per_proxy.md#per-proxy).

Tailscale Serve o Funnel con l'immagine Docker: [Tailscale Serve e Funnel con Docker](tailscale_docker.md#tailscale).

**Nessun tuo proxy davanti a LibreFolio?** Allora l'header di inoltro (`X-Forwarded-For`, `Forwarded` o `X-Real-IP`)
che ha fatto scattare l'avviso è stato inviato da:

- un visitatore sulla tua rete o VPN;
- con Docker Desktop esposto direttamente, qualsiasi visitatore;
- qualsiasi visitatore IPv6 che il proxy di Docker trasmette ([Limiti](../connection_checks.md#limits)).

Non elencare nulla.

**Header di inoltro da un indirizzo pubblico.** Ottengono solo un `info`:

- nel log, una volta per processo del server, anche con `headers`:

    ```text
    Forwarding headers from a public address were ignored: if a proxy on a public address forwards the requests, list it in FORWARDED_ALLOW_IPS
    ```

- nei controlli di sicurezza, dove `platform.client_address` resta un avviso se è stato incontrato anche un proxy
  come sopra.

Quelle richieste continuano a essere conteggiate con l'indirizzo della connessione.
Sono innocue quando nessun tuo proxy ha un indirizzo pubblico: un visitatore, o un proxy proprio, può aggiungere tali
header.
