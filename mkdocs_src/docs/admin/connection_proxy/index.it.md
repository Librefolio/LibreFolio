# 🧰 Verifica della sicurezza della connessione: dietro un proxy inverso

LibreFolio **dietro un proxy inverso** come Nginx, Caddy, Traefik o Tailscale Serve: quali header deve inviare il
proxy, che cosa imposti nel `.env` di LibreFolio e, proxy per proxy, dove si scrive ogni cosa.

Per vedere ciò che ottengono i tuoi utenti (indicatore, vista del server, cookie di sessione), parti da
[Verifica della sicurezza della connessione](../connection_checks.md).

| Pagina | Cosa tratta |
| --- | --- |
| 🧭 [L'indirizzo del visitatore dietro un proxy](visitor_address.md) | Come l'indirizzo del visitatore arriva a LibreFolio, perché conta e i due modi per fornirlo |
| 🗺️ [Il percorso, configurazione per configurazione](paths.md) | Quale indirizzo vede LibreFolio nelle quattro configurazioni più comuni, prima e dopo l'impostazione |
| 🧩 [Il tuo proxy, passo per passo](per_proxy.md) | Cosa scrivere per Nginx, Caddy, Traefik, Tailscale e Fly.io, e come aggiungere [HSTS](per_proxy.md#hsts) |
| 🕵️ [Quando LibreFolio non si fida del tuo proxy](untrusted_proxy.md) | L'avviso nel log, cosa cambia e come risolverlo |
| 🐳 [Tailscale Serve e Funnel con Docker](tailscale_docker.md) | Le configurazioni Tailscale che raggiungono il container di LibreFolio tramite Docker |

---

## 🧰 Dietro un proxy inverso {: #reverse-proxy }

Il proxy riceve la connessione HTTPS e la passa a LibreFolio su HTTP in chiaro.
LibreFolio viene a sapere dell'HTTPS, e del visitatore, solo da due header del proxy:

| Header | Cosa dice a LibreFolio |
| --- | --- |
| `X-Forwarded-Proto: https` | Il browser usa HTTPS. Con `SESSION_COOKIE_SECURE=auto` (predefinito) il cookie di sessione è contrassegnato `Secure`. |
| `X-Forwarded-For` | L'indirizzo del visitatore. L'indicatore vede da dove si connettono gli utenti ([L'indirizzo del visitatore](visitor_address.md#client-address)). |

Tailscale Serve e Funnel, Caddy e Traefik li inviano entrambi da soli.
Nginx no: le due righe da aggiungere sono nella sua scheda di [Il tuo proxy, passo per passo](per_proxy.md#per-proxy).

**Browser su HTTPS, ma cookie di sessione senza `Secure`?**
Il proxy non invia `X-Forwarded-Proto`, oppure `SESSION_COOKIE_SECURE` è `never`.
Gli amministratori vedono una riga in più nei dettagli dell'indicatore; il livello resta **Connessione: sicura**
(la connessione è cifrata, solo il cookie è privo di `Secure`):

> Il tuo browser usa HTTPS, ma il cookie di sessione non è contrassegnato come Secure. Fai in modo che il proxy inverso invii
> X-Forwarded-Proto (Nginx: `proxy_set_header X-Forwarded-Proto $scheme;`), oppure riporta
> SESSION_COOKIE_SECURE su auto se è impostato su never.

1. **Nella configurazione del proxy**: fai inviare `X-Forwarded-Proto` (Nginx: la prima riga della sua scheda in [Il tuo proxy, passo per passo](per_proxy.md#per-proxy)).
2. Ricarica LibreFolio: la riga scompare. Esci e accedi di nuovo: il browser riceve un cookie `Secure`.

??? tip "⚙️ Imposta invece `SESSION_COOKIE_SECURE`"

    Inviare l'header è la soluzione migliore.
    Se raggiungi LibreFolio sempre e solo tramite HTTPS, puoi invece scrivere **nel `.env` di LibreFolio**:

    ```bash
    SESSION_COOKIE_SECURE=always
    ```

    Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.
    Sull'host, riavvia `./dev.py server` (legge anch'esso `.env`). Poi esci e accedi di nuovo.

    Usa `never` solo per il raro proxy che dichiara HTTPS mentre il browser è su HTTP in chiaro.
    Tutte le opzioni: [Configurazione](../configuration/sessions.md#session-cookie-secure).

---

## 🔗 Correlati {: #related }

- 📄 **[Verifica della sicurezza della connessione](../connection_checks.md)** — Checklist, Cosa mostra l'indicatore, La vista del server, …
