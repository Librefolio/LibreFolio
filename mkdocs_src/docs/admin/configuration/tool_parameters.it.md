# 💻 Parametri impostati dagli strumenti {: #parameters-set-by-the-tools }

`./dev.py` e Docker Compose li impostano per te: modificali solo se sai perché.

## `HOST` {: #host }

Indirizzo su cui è in ascolto `./dev.py server`; `127.0.0.1` accetta solo connessioni locali. Docker Compose usa sempre `0.0.0.0`.

**Predefinito**: `0.0.0.0`.

## `LIBREFOLIO_LOG_LEVEL` {: #librefolio-log-level }

Sostituisce `LOG_LEVEL` quando impostata; `./dev.py server --debug` e `./dev.py server --test` la impostano su `DEBUG`.

**Predefinito**: non impostata: decide [`LOG_LEVEL`](server.md#log-level).

## `LIBREFOLIO_API_DOCS` {: #api-docs-debug }

Impostata su `1` da `./dev.py server --debug`, che attiva le pagine di documentazione dell'API ([`LIBREFOLIO_API_DOCS`](protections.md#librefolio-api-docs)).

**Predefinito**: `false`.

## `LIBREFOLIO_NO_SCHEDULER` {: #librefolio-no-scheduler }

Qualsiasi valore non vuoto, `0` incluso, disattiva le sincronizzazioni programmate dei prezzi e dei tassi FX. Impostata da `./dev.py server --no-scheduler`.

**Predefinito**: non impostata: le sincronizzazioni vengono eseguite.

## `LIBREFOLIO_TEST_MODE` {: #librefolio-test-mode }

`1`, `true`, `on` o `yes`, senza distinzione tra maiuscole e minuscole e senza contare gli spazi attorno, passa alla cartella dei dati di test. Solo per le esecuzioni di test di LibreFolio: `./dev.py server --test` e i runner di test la impostano, `./dev.py server` la disattiva.

**Predefinito**: non impostata: la cartella dei dati di produzione.

Un server avviato senza `./dev.py` (`uvicorn` direttamente, un'unità di servizio) la prende dal proprio ambiente. Su un'istanza in uso, fuori dal runner di test, i [controlli all'avvio](../configuration_security/startup_checks.md#startup-checks) la segnalano come errore.

## `LIBREFOLIO_TEST_DATA_DIR` {: #librefolio-test-data-dir }

Cartella dei dati di test; non può sovrapporsi a quella di produzione.

**Predefinito**: `./backend/data/test`.
