# 🗃️ Backup sul server {: #kept-backups }

Un backup creato dall'app o dalla riga di comando resta sul server finché non lo elimini, oppure finché la [pulizia automatica](#backup-cleanup) non lo rimuove. Gli amministratori vedono l'elenco in **Impostazioni › Amministrazione › Backup**, sotto *Backup su questo server*, e lo stesso elenco in **File › Backup**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="backups" alt="File, scheda Backup: i backup conservati sul server con la loro data, origine, tipo e dimensione, e i pulsanti Scarica ed Elimina" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! warning "💽 Scaricalo e conservalo altrove"

    Un backup che resta sullo stesso disco dei tuoi dati non è un vero backup: quando il disco si perde, i dati e i loro backup se ne vanno insieme. Scarica l'archivio e conservalo su un altro disco, su un NAS o fuori sede ([Copie fuori dal server](off_server.md#keep-copies)).

---

## 📋 Leggere l'elenco {: #list }

Ogni riga è un backup, con **Scarica** ed **Elimina**; **Elimina** lo rimuove subito dal server. Alcuni punti meritano una spiegazione:

- 🧭 **Fatto da**: **App** o **Riga di comando** (per **Pannello di hosting**, vedi «Dati di una versione precedente» in [Sul disco](#on-disk)).
- 🔐 Il tipo: normale, con password ([protetto](secure.md#secure)) o [sigillato](../backup_sealed.md#sealed).
- 📏 Fai clic sullo SHA-256 per copiare l'intero checksum e confrontalo con quello del file scaricato.
- 📦 **Una volta ripristinato**: lo spazio che il contenuto occupa una volta scompattato, cioè quello che servirà per un ripristino; passa il mouse sopra per vedere lo spazio occupato dal database, dai file caricati, dai report del broker e dagli altri file. Un backup senza questo dato mostra «—».
- 🔄 **Aggiorna**, in cima all'elenco, lo rilegge: un backup creato dalla riga di comando compare solo allora.

---

## 📁 Sul disco {: #on-disk }

Ogni backup ha una propria cartella in `backups/` della directory dei dati: il momento della creazione (UTC), l'origine (`ui` per l'app, `cli` per la riga di comando) e un breve codice che distingue due backup dello stesso secondo. L'archivio all'interno mantiene il suo nome abituale, `.zip`, `.lfbk` o `.tar`:

```text
backups/librefolio-backup-20261015-121500-ui-1a2b3c4d/librefolio-backup-20261015-121500.zip
```

`backups/.jobs/` contiene un backup in corso, uno non riuscito (rimosso dopo un'ora) e un backup richiesto dal pannello di hosting. Il pannello scarica il proprio backup e lo elimina; quello che non ha eliminato viene rimosso circa un'ora dopo che è terminato.

Il backup di un pannello di hosting non compare mai in questo elenco e la pulizia automatica non lo conteggia mai. I backup della riga di comando restano nello stesso posto: [Dove restano i backup](../cli_backup/create.md#backup-kept).

??? info "Dati di una versione precedente"

    Su un'istanza gestita da un provider di hosting, un backup del pannello di hosting conservato da una versione precedente mostra **Pannello di hosting** in **Fatto da**, e la sua cartella ha l'origine `panel`.

    I file `librefolio-backup-*.zip` sparsi in `backups/`, lasciati da una versione precedente, non sono nell'elenco e LibreFolio non li rimuove mai: eliminali tu stesso quando non ti servono più.

---

## 🧹 Pulizia automatica {: #backup-cleanup }

**Nel pannello chiuso Pulizia automatica**, nella sezione **Backup su questo server**, imposti due limiti, entrambi facoltativi:

| Limite | Cosa fa | Disattivato |
| --- | --- | --- |
| **Limite di spazio totale (MB)** | Quando i backup conservati pesano di più, i più vecchi vengono eliminati finché il resto non rientra | `0` |
| **Conserva i backup per (giorni)** | I backup più vecchi di questo numero di giorni vengono eliminati | `0` |

- 🛡️ **L'ultimo backup viene sempre conservato**, qualunque cosa dicano i limiti.
- ⏰ La pulizia viene eseguita dopo ogni backup e all'avvio di LibreFolio, al massimo una volta all'ora: una modifica salvata si applica entro un'ora.
- 🏠 **Self-hosted:** entrambi i limiti sono disattivati finché non li imposti.
- 🔍 Vengono puliti solo i backup dell'elenco: mai gli archivi sparsi in `backups/`, un backup in corso, uno non riuscito o il backup di un pannello di hosting, che viene rimosso da solo circa un'ora dopo che è terminato. I backup della riga di comando seguono gli stessi limiti.

!!! example "Un limite di 7 giorni"

    Fai un backup ogni notte e imposti **Conserva i backup per (giorni)** a *7*. Dopo il backup successivo, quelli più vecchi di sette giorni vengono eliminati; se i backup si fermano per un mese, l'ultimo resta.
