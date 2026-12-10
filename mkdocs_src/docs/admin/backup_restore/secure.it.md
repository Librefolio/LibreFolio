# 🔐 Backup protetti {: #secure }

Un backup protetto è l'archivio di un backup in chiaro, cifrato con una password a tua scelta, in un file proprietario di LibreFolio: `.lfbk`. Lo crei da [Impostazioni › Amministrazione › Backup](create_app.md#settings-backup) o con `backup create --encrypt` dalla [riga di comando](create_cli.md#command-line); ogni verifica e ripristino di questa pagina lo accetta, data la sua password.

- 🛡️ **Protegge il file a riposo.** Disco perduto, portatile rubato, copia su un cloud o un NAS: senza la password non si può leggere nulla, né i dati né i nomi dei file. Un file modificato o troncato viene rilevato all'apertura e rifiutato.
- 👁️ **Non protegge da chi conosce la password**: costui legge tutto, i dati di ogni utente e le chiavi dei provider di dati. Consegnalo solo a chi può ripristinare il backup, mai insieme al file.
- 🗝️ **Contiene la chiave dell'istanza**, se LibreFolio l'ha generata (`secrets/instance.key`): le chiavi salvate dei provider di dati viaggiano con il backup e il ripristino le ricifra con la chiave dell'installazione che lo riceve, la quale mantiene la propria. Una chiave impostata da te (`LIBREFOLIO_INSTANCE_KEY`, `LIBREFOLIO_INSTANCE_KEY_FILE`) non esce mai.
- 🆘 **Una password perduta non può essere recuperata.** LibreFolio non ne conserva copia e nient'altro apre il file.
- ⏳ **Lento da indovinare.** La chiave del file deriva dalla password tramite scrypt: 32 MiB di memoria e circa un decimo di secondo per tentativo, nulla per un backup, lento per chi prova password una dopo l'altra. Da qui le regole: almeno 12 caratteri, una lettera maiuscola, una lettera minuscola, una cifra e un simbolo.
- 💽 **Sul server, durante la creazione,** viene scritto prima l'archivio in chiaro, nella cartella di lavoro del backup dentro `backups/`, che solo l'utente del server può aprire; viene rimosso non appena il `.lfbk` è scritto, e quando il backup non riesce. Dopo un'interruzione brusca (blackout, `kill -9`), il successivo avvio di LibreFolio rimuove ciò che era rimasto in chiaro e il backup deve essere creato di nuovo. Una verifica decifra il backup allo stesso modo: [Verificare un backup](check.md#check).

La progettazione, per gli sviluppatori: [Backup protetti (`.lfbk`)](../../developer/architecture/security/secure-backups.md#secure-backups).
