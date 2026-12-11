# 🚀 3. Avvia e approva il Funnel {: #3-startup-and-approval }

1. **Sul server, nella cartella del `docker-compose.yml`**: avvia lo stack, servizio e sidecar insieme.

    ```bash
    docker compose up -d
    ```

2. **Nel log del container Tailscale**: al primo avvio compare il link di approvazione del nuovo nodo.

    ```bash
    docker logs -f tailscale-librefolio
    ```

    ```text
    Funnel is enabled, but the list of allowed nodes in the tailnet policy file does not include the one you are using.
    To give access to this node you can edit the tailnet policy file, or visit:

             https://login.tailscale.com/f/funnel?node=nsKGo6k9ZF11CNTRL
    ```

3. **Nel browser**: apri il link, accedi a Tailscale e approva l'attivazione di Funnel. Subito dopo, il log conferma l'URL pubblico e il proxy locale:

    ```text
    Available on the internet:

    https://librefolio.yourtailnet.ts.net/
    |-- proxy http://127.0.0.1:6040

    Press Ctrl+C to exit.
    ```

4. **Da una rete esterna**: attendi qualche minuto perché i record MagicDNS si propaghino, poi apri l'URL.

Risultato: il servizio è online. Nulla da configurare in LibreFolio: Funnel invia `X-Forwarded-Proto: https` e socat lo inoltra, quindi il [cookie di sessione](../../configuration/sessions.md#session-cookie-secure) è `Secure` con il predefinito `SESSION_COOKIE_SECURE=auto` (vedi Livello 3, Passaggio 1).

Per controllare il risultato: [Verifica della sicurezza della connessione](../../connection_checks.md#checklist).

??? question "🛠️ Il container si riavvia in loop o viene contrassegnato come unhealthy"

    Un problema persistente è un container che continua a riavviarsi (Docker, Portainer o CasaOS possono anche segnarlo *unhealthy*), non uno che sembra "in esecuzione" ma non funziona.
    **Nel log**, `docker logs tailscale-librefolio`: prima di ogni riavvio lo script stampa cosa è andato storto, di solito seguito da `Exiting so Docker restarts the container.` Cause più comuni:

    * **Un flag in `TS_EXTRA_ARGS` non ha un valore.** Questa variabile facoltativa (assente nel compose del [passaggio 2](compose.md#step-2-configure-docker-compose)) passa flag aggiuntivi a `tailscale up`, separati da spazi. Scrivi ogni valore come `--flag=value` o `--flag value`: `--advertise-tags=tag:container` e `--advertise-tags tag:container` funzionano entrambi.

        Un flag senza valore fa fallire `tailscale up`. Il motivo è nella riga subito dopo `Running 'tailscale up'`, sopra il testo di aiuto che inizia con `USAGE` (ad esempio `flag needs an argument: -advertise-tags`), seguito da `failed to auth tailscale: … tailscale up failed: exit status 2` e `containerboot exited before Tailscale was running.`
    * **Un pannello di gestione ha troncato il valore.** L'editor delle variabili d'ambiente di CasaOS (e pannelli simili) tronca un valore al secondo `=`: `TS_EXTRA_ARGS=--advertise-tags=tag:container` diventa `--advertise-tags`, che fallisce come sopra. In questi pannelli scrivi i flag con uno spazio: `--advertise-tags tag:container`.
    * **Manca una variabile obbligatoria**: lo script si arresta subito con `HOST_IP is not set` (o lo stesso messaggio per `HOST_PORT` o `TAILSCALE_FUNNEL_PORT`).
    * **Niente internet all'avvio**: il container si riavvia finché Tailscale non parte, poi funziona normalmente. È previsto.
    * **Avvio molto lento**: il log mostra `Tailscale is not running after 180s.`; aumenta `STARTUP_TIMEOUT`.
    * **Unhealthy, ma senza riavvio**: nessuna risposta positiva da `/healthz`. Se lo hai appena aggiunto, controlla che `TS_ENABLE_HEALTH_CHECK=true` sia impostato e che l'URL del test `healthcheck` corrisponda a `TS_LOCAL_ADDR_PORT`; altrimenti il nodo in quel momento non ha un IP Tailscale.

    Per tracciare ogni comando dello script: **nel `docker-compose.yml`**, aggiungi `DEBUG=1` alla sezione `environment`, ricrea il container e rileggi il log.

Poiché la sua chiave di autenticazione porta un tag, Tailscale disabilita per impostazione predefinita la scadenza della chiave per il container. Con una chiave senza tag, disabilitala come per il server (suggerimento alla fine del [Passaggio 0](../../service_exposure.md)).

<nav class="lf-step-nav" markdown>
[← 2. Configura Docker Compose](compose.md){ .lf-step-nav__prev }
[Verifica della sicurezza della connessione →](../../connection_checks.md){ .lf-step-nav__next }
</nav>
