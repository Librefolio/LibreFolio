# 🖥️ Server, dati e log {: #server-and-logs }

## `PORT` {: #port }

Porta del server web. Con Docker Compose, la porta aperta sull'host: il container resta sempre in ascolto su `6040`.

**Predefinito**: `6040`.

## `TEST_PORT` {: #test-port }

Porta del server di test (`./dev.py server --test`).

**Predefinito**: `6041`.

## `LIBREFOLIO_DATA_DIR` {: #librefolio-data-dir }

Cartella del database, degli upload, dei report del broker e dei log; un percorso relativo parte dalla cartella del progetto.

**Predefinito**: `./backend/data/prod`.

**`LIBREFOLIO_DATA_DIR` con Docker**: fissata a `/app/backend/data/prod-docker`. Per spostare i dati sull'host, **in `docker-compose.yml`** modifica il lato sinistro del volume `./LibreFolio-data`.

## `LOG_LEVEL` {: #log-level }

Quanto registra il server nei log: `TRACE`, `DEBUG`, `INFO`, `WARNING`, `ERROR` o `CRITICAL`.

**Predefinito**: `INFO`.

Con `DEBUG` o `TRACE`, l'app web scrive nella console del browser anche ogni chiamata al server non riuscita, comprese quelle rifiutate (una risposta `4xx`); agli altri livelli, solo gli errori del server, le chiamate rimaste senza risposta e le risposte che non riesce a leggere.

## `PREVIEW_CACHE_MAX_MB` {: #preview-cache-max-mb }

Memoria, in MB, della cache delle anteprime delle immagini, per ciascun processo del server.

**Predefinito**: `50`.
