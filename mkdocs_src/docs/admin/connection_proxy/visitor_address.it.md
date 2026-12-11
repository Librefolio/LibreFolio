# 🧭 L'indirizzo del visitatore dietro un proxy

Dietro un proxy, LibreFolio vede l'indirizzo del proxy finché non gli parli del proxy: prima cosa succede all'indirizzo lungo il percorso,
poi perché conta e come impostarlo.

## 🛤️ Cosa succede all'indirizzo del visitatore {: #address-path }

```mermaid
flowchart LR
    V["👤 Visitatore<br>203.0.113.7"] --> P["🔀 Proxy<br>aggiunge X-Forwarded-For"]
    P -->|"nuova connessione"| U["📊 uvicorn"]
    U -->|"prima"| B["vede il proxy"]
    U -->|"dopo"| A["vede 203.0.113.7"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class B no
    class A ok
```

Il visitatore si connette al proxy. Il proxy apre una sua connessione verso LibreFolio e scrive l'indirizzo del
visitatore in `X-Forwarded-For`. uvicorn, il server web di LibreFolio, vede la connessione arrivare dal proxy.

**Prima:** uvicorn ignora `X-Forwarded-For`, perché di default gli crede solo se arriva da `127.0.0.1`.
Per LibreFolio, tutti i visitatori hanno l'indirizzo del proxy.

**Dopo:** l'indirizzo del proxy è in `FORWARDED_ALLOW_IPS`. Quando una connessione arriva da lì, uvicorn legge
`X-Forwarded-For` e usa quell'indirizzo come quello del visitatore.

**Un proxy con un header suo**, come Fly.io con `Fly-Client-IP`: uvicorn non lo legge.
Lo legge LibreFolio, quando `LIBREFOLIO_CLIENT_IP_HEADER` lo nomina.

**Perché conta:** i limiti sugli accessi falliti e sulle email contano per indirizzo ([sezione seguente](#client-address)).

**Leggere il log.** uvicorn scrive una riga per richiesta, che inizia con l'indirizzo che vede:

| Riga del log | Cosa significa |
| --- | --- |
| `172.18.0.2:51234 - "GET … HTTP/1.1" 200 OK` | Prima: l'indirizzo del proxy, con la porta della sua connessione. |
| `203.0.113.7:0 - "GET … HTTP/1.1" 200 OK` | Dopo: l'indirizzo del visitatore. La porta è `0` perché l'header porta solo l'indirizzo. |
| `127.0.0.1:<port> - "GET /api/v1/system/health HTTP/1.1" 200 OK` | L'health check di Docker, eseguito dentro il container: lascialo da parte. |

Con `LIBREFOLIO_CLIENT_IP_HEADER` il log non cambia: uvicorn continua a scrivere l'indirizzo del proxy.
Solo i limiti di LibreFolio usano l'header.

---

## 🧭 L'indirizzo del visitatore {: #client-address }

LibreFolio limita alcune richieste per indirizzo del visitatore:

- gli accessi falliti ([Accessi falliti](../configuration_accounts/login_limit.md#login-limit));
- le email di registrazione, **Invia di nuovo il link** e le password dimenticate ([Email](../email/index.md)).

Dietro un proxy inverso le connessioni provengono dal proxy: se LibreFolio non apprende l'indirizzo di ogni
visitatore, tutte condividono quello del proxy e un unico conteggio:

- **Proxy su un indirizzo pubblico**: 50 accessi falliti attraverso il proxy, da chiunque, rifiuterebbero ogni
  tentativo di accesso attraverso di esso, anche con la password corretta, fino a 15 minuti.
- **Proxy su un indirizzo locale**, come un container proxy davanti all'immagine Docker: LibreFolio esclude invece
  quegli accessi dal conteggio per indirizzo e li conta solo per nome utente o indirizzo email, un unico conteggio per tutti quelli dietro il proxy
  ([Quando LibreFolio non si fida del tuo proxy](untrusted_proxy.md#untrusted-proxy)).

Fai apprendere a LibreFolio l'indirizzo di ogni visitatore **nel `.env` di LibreFolio** (o nell'ambiente del
container), con una di queste due variabili:

| Variabile | Quando | Valore |
| --- | --- | --- |
| `FORWARDED_ALLOW_IPS` | Il proxy inoltra l'indirizzo del visitatore in `X-Forwarded-For`: uvicorn, il server web di LibreFolio, lo legge solo dalle connessioni che provengono da un indirizzo elencato qui (`127.0.0.1` se non impostata). | L'indirizzo del proxy **così come lo vede LibreFolio**, o la sua rete. Con Docker: l'indirizzo del container del proxy o la sua rete Docker, come `172.18.0.0/16` (`docker network inspect`, con il nome della rete, mostra entrambi). Guida: [Password dimenticate](../email_flows/forgot_password.md#forgot-password). |
| `LIBREFOLIO_CLIENT_IP_HEADER` | Il proxy scrive l'indirizzo del visitatore in un header tutto suo. | Il nome di quell'header: `Fly-Client-IP` (Fly.io), `X-Real-IP` (Nginx). |

Dopo ogni modifica al `.env`, riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.
Sull'host, riavvia `./dev.py server`. LibreFolio legge la variabile una volta per processo del server.

!!! warning "⚠️ Fidati solo di indirizzi usati esclusivamente dal tuo proxy"

    In `FORWARDED_ALLOW_IPS`, un'intera rete include il suo gateway, che è anche l'indirizzo delle connessioni
    effettuate sul server stesso ([Tailscale con Docker](tailscale_docker.md#tailscale)).

!!! warning "🚧 Solo quando ogni richiesta passa attraverso il proxy"

    LibreFolio crede all'header di `LIBREFOLIO_CLIENT_IP_HEADER`, chiunque lo invii.
    Imposta la variabile solo se i tuoi visitatori raggiungono LibreFolio esclusivamente attraverso quel proxy.
    Chi lo raggiunge direttamente, sulla sua porta (`PORT`, 6040 per impostazione predefinita) o per qualsiasi altro
    percorso, può inviare l'header e scegliere qualsiasi indirizzo: per aggirare i limiti o per esaurire quelli di
    qualcun altro.

??? note "📏 Regole di `LIBREFOLIO_CLIENT_IP_HEADER`"

    - **Un solo indirizzo, scritto dal proxy stesso.** Mai un valore che il proxy inoltra dal visitatore.
    - **`X-Forwarded-For` e `Forwarded` sono rifiutati**: contengono un elenco il cui primo indirizzo è scelto dal
      visitatore. Per `X-Forwarded-For`, elenca invece il tuo proxy in `FORWARDED_ALLOW_IPS`.
    - **Un valore errato impedisce l'avvio del server**, con un errore che nomina la variabile.
      Errato: uno di quei due header, oppure un valore che non è il nome di un header (uno spazio, un `:`).
      Maiuscole/minuscole e spazi attorno al nome non hanno importanza. Un valore vuoto equivale a non impostarla.
    - **Richiesta senza l'header** → conteggiata con l'indirizzo della connessione.
    - **Header che LibreFolio non può usare** → conteggiata con l'indirizzo della connessione.
      Inutilizzabile: la richiesta lo trasporta due volte, oppure contiene un elenco, un indirizzo con una porta o
      qualsiasi cosa diversa da un singolo indirizzo IP. Il log presenta un avviso per ogni processo del server:

        ```text
        Client address header unusable: using the connection's address
        ```

        Con il nome dell'header in `header`, quante volte la richiesta lo trasportava in `lines` e la lunghezza
        totale di tali righe in `length`; mai il valore stesso. Controlla come il tuo proxy imposta l'header.

    - **Nessun profilo lo imposta**: l'header dipende dal proxy davanti a ciascuna istanza.
    - **L'indicatore non lo usa**: continua a leggere `X-Forwarded-For`, come spiega
      [La vista del server](../connection_checks.md#server-view).
