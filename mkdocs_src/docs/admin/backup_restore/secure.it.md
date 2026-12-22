# 🔐 Backup sicuri {: #secure }

Un backup sicuro è l'archivio di un backup in chiaro, cifrato con una password che scegli tu, in un file proprio di LibreFolio: `.lfbk`. Lo crei da [Impostazioni › Amministrazione › Backup](create_app.md#settings-backup) oppure con `backup create --encrypt` dalla [riga di comando](create_cli.md#secure-cli); ogni verifica e ogni ripristino lo accettano se viene fornita la password.

!!! warning "🆘 Una password persa non può essere recuperata"

    LibreFolio non ne conserva alcuna copia, e nient'altro apre il file. Conservala in un gestore di password, separatamente dall'archivio.

---

## 🛡️ Cosa protegge {: #protects }

- 💼 **Il file a riposo.** Disco perso, portatile rubato, copia su un cloud o su un NAS: senza la password non si può leggere nulla, né i dati né i nomi dei file. Un file modificato o troncato viene rilevato all'apertura e rifiutato.
- 🗝️ **Le chiavi dei provider di dati viaggiano con il backup**, quando la chiave dell'istanza è stata generata da LibreFolio: il ripristino le cifra nuovamente con la chiave dell'installazione che riceve il backup ([La chiave dell'istanza](instance_key.md#instance-key)). Una chiave impostata da te (`LIBREFOLIO_INSTANCE_KEY`, `LIBREFOLIO_INSTANCE_KEY_FILE`) non esce mai.
- ⏳ **Lento da indovinare.** La chiave del file deriva dalla password tramite scrypt: 32 MiB di memoria e circa un decimo di secondo per tentativo, nulla per un singolo backup, lento per chi prova le password una dopo l'altra. Da qui le regole: almeno 12 caratteri, una lettera maiuscola, una lettera minuscola, una cifra e un simbolo.

---

## 👁️ Cosa non protegge {: #does-not-protect }

Chiunque conosca la password legge tutto: i dati di ogni utente e le chiavi dei provider di dati. Consegnala solo a chi è autorizzato a ripristinare il backup, mai insieme al file.

Per i backup creati senza che nessuno sia alla tastiera, senza una password sul disco del server, usa un [backup sigillato](../backup_sealed.md#sealed): solo una chiave privata tua lo apre.

??? info "💽 L'archivio in chiaro sul server, mentre il backup viene creato"

    L'archivio in chiaro viene scritto per primo, nella [cartella di lavoro](../filesystem.md#work-folder) del backup, fuori dalla cartella dati, che solo l'utente del server può aprire. Viene rimosso non appena il file `.lfbk` è stato scritto, e anche quando il backup fallisce.

    Dopo un'interruzione brusca (mancanza di corrente, `kill -9`), all'avvio successivo LibreFolio rimuove ciò che era rimasto in chiaro, e il backup deve essere rifatto. Una verifica decifra il backup allo stesso modo: [Verifica di un backup](check.md#check).

La progettazione, per gli sviluppatori: [Backup sicuri (`.lfbk`)](../../developer/architecture/security/secure-backups.md#secure-backups).

---

<nav class="lf-step-nav" markdown>
[← Panoramica](index.md){ .lf-step-nav__prev }
[2. Verifica di un backup →](check.md){ .lf-step-nav__next }
</nav>
