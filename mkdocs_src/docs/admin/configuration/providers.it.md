# 📈 Provider di prezzi e importazione dai broker {: #providers-and-imports }

**Pause dei provider**, le prime due opzioni: durante una pausa nessuna richiesta raggiunge il provider. Attive per impostazione predefinita. Il `Retry-After` di un provider può comunque chiedere di più, fino a un giorno. Un valore inutilizzabile in una delle due variabili non arresta il server: nel log compare un errore e si applicano entrambi i valori predefiniti.

## `LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS` {: #librefolio-provider-cooldown-base-seconds }

La prima pausa di un provider di prezzi che risponde «troppe richieste» (HTTP 429); ogni rifiuto consecutivo raddoppia la pausa successiva. Un numero intero di secondi da `0` a `86400`; `0` disattiva le pause. Vedi [Pause dei provider](../settings/provider_pauses.md#provider-pauses).

**Predefinito**: `60`.

## `LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS` {: #librefolio-provider-cooldown-max-seconds }

La pausa più lunga raggiunta dal raddoppio: un numero intero di secondi da `1` a `86400`, non inferiore alla prima pausa mentre le pause sono attive. Il `Retry-After` di un provider può comunque chiedere di più, fino a un giorno. Vedi [Quanto dura una pausa](../settings/provider_pauses.md#provider-pauses-length).

**Predefinito**: `3600`.

## `LIBREFOLIO_PROBE_RATE_LIMIT` {: #librefolio-probe-rate-limit }

Quante volte al minuto un utente può testare le impostazioni di un provider di prezzi (**Verifica configurazione** nel modulo dell'asset; anche **Chiedi al provider** conta). Un numero intero da `0` a `10000`; `0` disattiva il limite.

**Predefinito**: `30`.

I test possono chiamare il provider; superato il limite, il modulo indica all'utente quando riprovare.

`0` solo per un'istanza di test (lo fa `./dev.py server --test`): nel log compare un avviso a ogni avvio. Letta a ogni test: una modifica si applica senza riavvio. Un valore inutilizzabile non arresta il server: nel log compare un errore e si applica `30`.

## `LIBREFOLIO_BRIM_PREWARM` {: #librefolio-brim-prewarm }

Opzionale. `true` rende pronti all'avvio i worker per l'importazione dei report dei broker, con i plugin di importazione caricati. Vedi [Architettura BRIM → Precaricamento e riscaldamento](../../developer/backend/brim/architecture/concurrency.md#parse-pool-warm-up).

**Predefinito**: `false` (`true` in modalità test).

La prima importazione da broker dopo un avvio è circa 4 secondi più veloce, al costo di circa 80 MB di memoria fin dall'avvio e di circa 1,4 secondi di CPU a ogni avvio; su una macchina cloud piccola costano più dei secondi risparmiati, perciò è disattivata.

Valori validi: `true` o `false`; anche `1`/`0`, `yes`/`no` e `on`/`off`, senza distinzione tra maiuscole e minuscole. Qualsiasi altro valore non arresta il server, a differenza delle opzioni principali: nel log compare un avviso all'avvio e l'opzione resta disattivata.
