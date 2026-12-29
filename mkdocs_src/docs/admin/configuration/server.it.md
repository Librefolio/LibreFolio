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

## `LIBREFOLIO_WORK_DIR` {: #librefolio-work-dir }

Cartella dei file di cui un backup o una verifica di ripristino ha bisogno solo mentre è in corso: la copia del database, l'archivio in costruzione, un archivio caricato. Impostala quando la cartella predefinita è in RAM o su un disco con troppo poco spazio per un backup. Vedi [La cartella di lavoro](../filesystem.md#work-folder).

**Predefinito**: `librefolio-<user id>/` nella cartella temporanea del sistema (`TMPDIR`, altrimenti `/tmp`), come `/tmp/librefolio-1000/`: ogni utente della macchina ha la propria.

- 📁 LibreFolio aggiunge una sottocartella per istanza, otto caratteri calcolati dal percorso della directory dei dati: due istanze sulla stessa macchina non ne condividono mai una.
- 🔒 Un percorso assoluto, mai dentro la directory dei dati né in una cartella che la contiene. Deve essere una cartella reale (non un link), di proprietà dell'utente con cui gira LibreFolio, con permessi `0700`; LibreFolio la crea così quando manca.
- ⛔ Una cartella che infrange una regola ferma il server all'avvio. Il log nomina la cartella e la variabile da cambiare.

!!! warning "🧠 Una cartella temporanea in RAM"

    Su molti sistemi Linux `/tmp` è un disco RAM (`tmpfs`): esegui `findmnt /tmp` per vederlo. Lì un backup grande riempie la memoria della macchina. Punta `LIBREFOLIO_WORK_DIR` a una cartella su disco che l'utente di LibreFolio può creare, come `/home/librefolio/work`, oppure creala prima, di proprietà di quell'utente, con `chmod 700`.

## `LIBREFOLIO_CACHE_DIR` {: #librefolio-cache-dir }

Cartella delle copie che LibreFolio può scaricare di nuovo, come i font dell'anteprima PDF. Vedi [La cartella della cache](../filesystem.md#cache).

**Predefinito**: `librefolio-cache-<user id>/` nella cartella temporanea del sistema (`TMPDIR`, altrimenti `/tmp`).

La stessa sottocartella per istanza e le stesse regole di [`LIBREFOLIO_WORK_DIR`](#librefolio-work-dir). LibreFolio non la svuota mai.

## `SQLITE_TMPDIR` {: #sqlite-tmpdir }

Cartella dei file temporanei che SQLite scrive per le query grandi. Contengono i tuoi dati, quindi per impostazione predefinita restano nella directory dei dati. Lasciala non impostata. Vedi [`.sqlite-tmp/`](../filesystem.md#sqlite-tmp).

**Predefinito**: _non impostata_: `.sqlite-tmp/` nella directory dei dati, svuotata a ogni avvio.

Una cartella che imposti viene usata così com'è: LibreFolio non la svuota mai.

## `LOG_LEVEL` {: #log-level }

Quanto registra il server nei log: `TRACE`, `DEBUG`, `INFO`, `WARNING`, `ERROR` o `CRITICAL`.

**Predefinito**: `INFO`.

Con `DEBUG` o `TRACE`, l'app web scrive nella console del browser anche ogni chiamata al server non riuscita, comprese quelle rifiutate (una risposta `4xx`); agli altri livelli, solo gli errori del server, le chiamate rimaste senza risposta e le risposte che non riesce a leggere.

## `PREVIEW_CACHE_MAX_MB` {: #preview-cache-max-mb }

Memoria, in MB, della cache delle anteprime delle immagini, per ciascun processo del server.

**Predefinito**: `50`.

## `LIBREFOLIO_AI_EXPORT_PROCESSES` {: #librefolio-ai-export-processes }

Il numero massimo di processi che un [AI Export](../../user/ai-export/index.md) può usare per calcolare gli indicatori dei tuoi asset, compreso il server. Con più processi finisce prima, ma usa più memoria e più CPU; `1` lascia tutto al server ed è il valore che usa meno CPU.

**Predefinito**: _non impostato_: decide LibreFolio, secondo il numero di asset, le CPU e la memoria libera.

- È un tetto: con un numero più alto LibreFolio usa comunque solo ciò che la macchina può dare.
- Quando LibreFolio vede che le sue CPU appartengono a un solo core del processore, anche se sono due, il server lavora già da solo.
- `2` è il server più un altro processo al lavoro. Da `3` in su, un processo in più distribuisce il lavoro senza calcolare: con `4` ne vedi cinque.
- Un testo, `0` o un numero negativo viene scritto nel log all'avvio e non conta.
