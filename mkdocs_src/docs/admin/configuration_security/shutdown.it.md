# ⏹️ Arresto del server {: #shutdown }

Quando gli viene chiesto di fermarsi, il server deve farlo entro il **budget di arresto**: 8 secondi se non lo cambi,
contati dal segnale (SIGTERM da `docker stop`, `docker compose down` o un riavvio; SIGINT da Ctrl+C).

**Dove:** nel **file `.env`**.

## `LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS` {: #librefolio-shutdown-timeout-seconds }

Il budget di arresto, in secondi. Alzalo insieme al tempo del container stesso (avviso sotto).

**Predefinito**: `8`.

Un intero da `2` a `600`, oppure `0` per nessun limite. Un valore che non può essere usato non ferma il server, a differenza delle
[opzioni principali](../configuration/index.md#main-options): il log dice
`Shutdown budget setting cannot be used: the default applies`, e il budget resta a 8 secondi.

## `UVICORN_TIMEOUT_GRACEFUL_SHUTDOWN` {: #uvicorn-timeout-graceful-shutdown }

Quanti secondi uvicorn, il web server, attende le richieste in corso.

**Predefinito**: 3/8 del budget: `3` con il budget predefinito.

L'immagine Docker e `./dev.py server` lo calcolano dal budget. Un valore tuo ha la precedenza: tienilo sotto il budget, che conta comunque per l'intero arresto.

## ⏱️ Come viene speso il budget {: #budget }

In quest'ordine:

1. **Richieste in corso**: il web server non ne accetta di nuove e concede a quelle in esecuzione 3/8 del budget, 3
   secondi per impostazione predefinita. Poi interrompe quelle ancora in corso, come un lungo import da un broker: ciò
   che non avevano ancora salvato torna allo stato precedente (rollback), e si ripetono quando LibreFolio è di nuovo
   attivo.
   Un piano degli Strumenti in corso di calcolo non aspetta: finisce subito, al segnale. La pagina tiene il piano che
   già mostra, oppure dice che il servizio non è disponibile e propone di riprovare.
2. **Il lavoro del server stesso**: sincronizzazioni pianificate, processi worker, cache… si fermano uno dopo l'altro,
   ciascuno entro il tempo rimasto. L'ultimo passo termina i processi figli ancora in esecuzione (import da broker,
   simulazioni di rischio, Strumenti): nessuno sopravvive al server.
3. **Budget esaurito**: se qualcosa trattiene ancora il server, termina comunque con [stato di uscita 75](#exit-status), e il log dice
   cosa era ancora in esecuzione: `Shutdown budget exhausted: ending the process`.

!!! warning "🐳 Dai al container più tempo del budget"

    Docker dà a un container 10 secondi per fermarsi, poi lo uccide: il budget predefinito di 8 secondi va bene.
    Se alzi `LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS`, dai al container almeno 2 secondi in più, altrimenti Docker uccide
    il server dopo 10 secondi, qualunque sia il suo budget.

    **In `docker-compose.yml`**, sul servizio `librefolio`, lascia il resto com'è e aggiungi:

    ```yaml
    services:
      librefolio:
        stop_grace_period: 32s  # for LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS=30
    ```

    Poi esegui `docker compose up -d`.

`./dev.py server` mantiene quel margine da solo: dopo un Ctrl+C attende fino al budget più 2 secondi, poi termina il
server ([Avvia il server](../cli_tools/server.md#start-the-server)).

## 🚦 Stato di uscita {: #exit-status }

Il codice con cui termina il processo del server, o il suo container. `docker inspect -f '{{.State.ExitCode}}' librefolio`
lo mostra.

| Stato di uscita | Che cosa è successo |
| --- | --- |
| `143` | Fermato in tempo da SIGTERM: `docker stop`, `docker compose down` |
| `130` | Fermato in tempo da SIGINT: Ctrl+C |
| `0` | Fermato con più processi del server (`--workers`) |
| `75` | Il budget di arresto è finito, durante un arresto o durante il riavvio che applica un ripristino. Non c'è nulla di rotto: riavvialo |
| `3`, `1` | Il server non è riuscito ad avviarsi: il log dice perché |
| `137` | Ucciso: il container aveva meno tempo del budget, o la memoria è finita |

??? info "Con più processi del server"

    Ogni processo ha il suo budget. Quello che lo esaurisce viene terminato da solo: il server si ferma comunque con `0`,
    e solo il log dice `Shutdown budget exhausted: ending the process`.
