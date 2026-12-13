# 🔑 Sessioni di accesso e reverse proxy {: #sessions-and-proxies }

## `JWT_SECRET` {: #jwt-secret }

Chiave che firma le sessioni di accesso. Vedi [Mantenere gli utenti connessi](../index.md#session-persistence).

**Predefinito**: _non impostato_.

**`JWT_SECRET`** non impostata, vuota o composta solo da spazi: una nuova chiave a ogni avvio, quindi tutti devono accedere di nuovo dopo un riavvio. `JWT_SECRET_FILE` la legge invece da un file: vedi [Segreti](../configuration_secrets/secrets.md#secrets).

## `SESSION_COOKIE_SECURE` {: #session-cookie-secure }

Quando il cookie della sessione di accesso viene inviato solo tramite HTTPS: `auto` (se il browser usa HTTPS), `always` o `never`. Vedi [HTTPS e reverse proxy](#https-and-proxies).

**Predefinito**: `auto`.

### 🔒 HTTPS e reverse proxy — il cookie di sessione {: #https-and-proxies }

`SESSION_COOKIE_SECURE` decide quando il cookie che mantiene gli utenti connessi è `Secure`: il browser lo invia allora solo tramite HTTPS. Maiuscole/minuscole e spazi attorno al valore non contano; qualsiasi altro valore arresta il server all'avvio con un errore.

| Valore | Quando usarlo |
| --- | --- |
| `auto` (predefinito) | `Secure` quando il browser ha raggiunto LibreFolio tramite HTTPS, cioè quando il reverse proxy lo dichiara con l'header `X-Forwarded-Proto: https` (conta solo il primo valore). Nessun elenco di proxy attendibili da configurare: l'header può solo attivare `Secure`, mai disattivarlo. Su HTTP in chiaro (`http://localhost:6040`, un IP della LAN, l'IP Tailscale dei Livelli 1 e 2 in [Esposizione sicura](../service_exposure.md)) il cookie non è `Secure` e l'accesso funziona. |
| `always` | Sempre `Secure`: installazione raggiunta solo tramite HTTPS. Su HTTP in chiaro il browser scarta il cookie e l'accesso non resta attivo: la pagina successiva riporta al login. |
| `never` | Mai `Secure`. Via d'uscita quando un proxy invia `X-Forwarded-Proto: https` a un browser che usa HTTP in chiaro, come Nginx con `proxy_set_header X-Forwarded-Proto https;` codificato a mano in un blocco `server` in HTTP in chiaro: con `auto`, quel browser tornerebbe al login dopo ogni accesso. Meglio correggere il proxy (`$scheme` invece di `https`); `never` è il fallback. |

Con `auto`, dietro un reverse proxy HTTPS il proxy deve inviare `X-Forwarded-Proto`:

- **Tailscale Serve e Funnel** (Livelli 3 e 4 in [Esposizione sicura](../service_exposure.md)), **Caddy** e **Traefik** lo inviano da soli: nulla da configurare.
- **Nginx** non lo fa. **Nella configurazione di Nginx**, nel blocco `location` che fa da proxy per LibreFolio, aggiungi:

    ```nginx
    proxy_set_header X-Forwarded-Proto $scheme;
    ```

- **Qualsiasi altro proxy**: fallo inviare l'header. Oppure, se LibreFolio è raggiungibile solo tramite esso, **nel `.env`**:

    ```bash
    SESSION_COOKIE_SECURE=always
    ```

Per verificare nel browser se il cookie di sessione è `Secure`: [Verifica della sicurezza della connessione](../connection_checks.md#session-cookie).

## `LIBREFOLIO_CLIENT_IP_HEADER` {: #librefolio-client-ip-header }

Dietro un reverse proxy, l'header in cui questo trasmette l'indirizzo del visitatore, come `Fly-Client-IP` su Fly.io. Vedi [L'indirizzo del visitatore](../connection_proxy/visitor_address.md#client-address).

**Predefinito**: _non impostato_.

Impostala solo se ogni richiesta attraversa quel proxy.
