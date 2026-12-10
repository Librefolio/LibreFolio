# 🗃️ Backup conservati sul server {: #kept-backups }

Un backup creato dall'app o dalla riga di comando resta sul server finché non lo elimini tu, o finché non lo rimuove la [pulizia automatica](#backup-cleanup). Ognuno ha una cartella propria in `backups/` della directory dei dati: momento di creazione (UTC), origine (`ui` app, `cli` riga di comando, `panel` pannello di hosting) e un codice breve che distingue due backup dello stesso secondo. L'archivio all'interno mantiene il suo nome abituale, `.zip`, `.lfbk` o `.tar`:

```text
backups/librefolio-backup-20261015-121500-ui-1a2b3c4d/librefolio-backup-20261015-121500.zip
```

`backups/.jobs/` contiene solo un backup in corso o uno non riuscito, rimosso dopo un'ora.

**Dove li vedi**: **Impostazioni › Amministrazione › Backup**, sotto *Backup su questo server*, oppure **File › Backup**, lo stesso elenco; solo amministratori. **Aggiorna**, in cima all'elenco, lo rilegge: un backup creato dalla riga di comando appare solo allora. Per ciascun backup:

- 📅 data e ora di creazione, e origine (**Fatto da**): **App**, **Riga di comando** o, su un'istanza gestita da un provider di hosting, **Pannello di hosting**;
- 🔐 tipo: semplice, con password ([protetto](secure.md#secure)) o [sigillato](../backup_sealed.md#sealed);
- 📏 dimensione e SHA-256: fai clic per copiare l'intero checksum e confrontarlo con quello del file scaricato;
- 📦 **Una volta ripristinato**: lo spazio occupato dai suoi contenuti una volta ripristinati, non compressi, cioè quello che occuperà un ripristino; passa il puntatore sopra per vederne le parti: il database, i file caricati, i report del broker e gli altri file. Un backup senza questo dato mostra «—»;
- ⬇️ **Scarica** e 🗑️ **Elimina**, che rimuove subito il backup dal server.

!!! warning "💽 Scaricalo e conservalo altrove"

    Un backup che resta sullo stesso disco dei tuoi dati non è un vero backup: quando il disco si perde, i dati e i suoi backup se ne vanno insieme. Scarica l'archivio e conservalo su un altro disco, un NAS o fuori sede ([Tenere le copie fuori dal server](off_server.md#keep-copies)).

??? info "Dati da una versione precedente"

    I file sciolti `librefolio-backup-*.zip` in `backups/`, lasciati da una versione precedente, non sono nell'elenco e LibreFolio non li rimuove mai: eliminali tu quando non ti servono più.

## 🧹 Pulizia automatica {: #backup-cleanup }

**Nel pannello chiuso Pulizia automatica**, nella sezione **Backup su questo server** di **Impostazioni › Amministrazione › Backup** o di **File › Backup**, imposti due limiti, entrambi facoltativi:

| Limite | Cosa fa | Disattivato |
| --- | --- | --- |
| **Limite di spazio totale (MB)** | Quando i backup conservati pesano di più, i più vecchi vengono eliminati finché il resto non rientra | `0` |
| **Conserva i backup per (giorni)** | Un backup più vecchio viene eliminato | `0` |

- 🛡️ **Il backup più recente viene sempre conservato**, qualunque cosa dicano i limiti.
- ⏰ La pulizia viene eseguita dopo ogni backup e all'avvio di LibreFolio, al massimo una volta all'ora: una modifica salvata si applica entro un'ora.
- 🏠 **Self-hosted:** entrambi i limiti sono disattivati finché non li imposti.
- 🔍 Vengono puliti solo i backup dell'elenco: mai gli archivi sciolti più vecchi in `backups/`, un backup in corso o uno non riuscito.
- ⌨️ I backup da riga di comando restano nello stesso posto e seguono gli stessi limiti: [Dove restano i backup](../cli_backup/create.md#backup-kept).
