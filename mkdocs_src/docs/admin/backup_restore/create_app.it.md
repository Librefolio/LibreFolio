# 🖱️ Da Impostazioni › Amministrazione › Backup {: #settings-backup }

1. Apri **Impostazioni › Amministrazione › Backup** (solo gli amministratori hanno la scheda), sezione **Esegui il backup dell'istanza**.
2. Scegli il tipo:
    - **In chiaro** (predefinito): *Un semplice .zip: chiunque abbia il file vede tutti i dati e, su un'altra istanza, le chiavi dei provider di dati devono essere inserite di nuovo.*
    - **Protetto**: *Un .lfbk cifrato con una password a tua scelta: solo quella password lo apre e una password perduta non può essere recuperata. Contiene anche le chiavi dei provider di dati.* Vedi [Backup protetti](secure.md#secure).
3. Per un backup protetto, digita la password in **Password del backup** e di nuovo in **La stessa password di nuovo**. Si applicano le regole previste per le password degli account, fornite dal server: l'indicatore sotto il primo campo le elenca mentre digiti (*Almeno 12 caratteri*, *Una lettera maiuscola*, *Una lettera minuscola*, *Un numero*, *Un carattere speciale*) e mostra quanto è robusta. Finché i due campi sono diversi, appare *Le due password sono diverse.* e **Crea backup** resta disabilitato.
4. Fai clic su **Crea backup**. I campi della password si svuotano subito; la scheda segue il backup fase per fase (un backup protetto termina con *Cifratura con la tua password*).
5. Quando appare **Backup pronto**, fai clic su **Scarica**. Il browser salva `librefolio-backup-20261015-121500.zip` (data e ora di avvio, in UTC), oppure `.lfbk` per un backup protetto, che la scheda contrassegna con *Cifrato con la tua password: conservalo al sicuro, LibreFolio non può recuperarlo.*

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="backup-ready" alt="La scheda Backup in Backup pronto: nome, dimensione e data dell'archivio, con i pulsanti Scarica ed Elimina dal server" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Buono a sapersi:

- 🔑 **Conserva la password di un backup protetto** in un gestore di password, separatamente dall'archivio: LibreFolio non ne conserva copia e, senza di essa, nessuno apre l'archivio, te compreso.
- 💾 Una copia resta sul server, nell'elenco dei [backup conservati sul server](kept.md#kept-backups), finché non la elimini o la [pulizia automatica](kept.md#backup-cleanup) non la rimuove: scaricala da lì anche più tardi. Una copia sullo stesso disco dei dati non è un vero backup: conservala altrove ([Tenere le copie fuori dal server](off_server.md#keep-copies)). **Elimina dal server** la rimuove subito; **Crea un nuovo backup** ne avvia un altro.
- ⚠️ **Il backup è completo, con avvisi**: il database non ha superato il controllo di integrità o ha riferimenti interrotti ed è stato archiviato così com'è; oppure alcuni file sono stati esclusi; oppure, per un backup protetto, non è stato possibile usare la chiave dell'istanza ed è stata esclusa ([Creare un backup protetto](../backup_moving.md#secure-problems)). L'archivio viene comunque scritto: leggi gli avvisi prima di affidarti a esso.
- 🚦 **È in corso un altro backup** (dall'app o dalla riga di comando): la scheda lo indica, riprova quando termina.

Cosa fa la scheda con un backup già in corso:

| Backup in corso | La scheda |
| --- | --- |
| In chiaro, avviato da questa o da un'altra scheda dell'app, la cui risposta non è mai arrivata (connessione caduta all'avvio) | Non perso: il successivo **Crea backup** lo trova, lo segue e ne offre il download |
| Protetto, non avviato da questa scheda | Mai seguito: solo la sua password apre l'archivio. La scheda indica che è in corso un altro backup |
| Qualsiasi, mentre la scheda offre già un archivio | Continua a offrire il proprio e si limita a indicare che è in corso un altro backup |
| Avviato dalla riga di comando | Non seguito: il suo archivio va altrove |

La scheda non dice mai quale backup è in corso: lo fa la console del browser (id e origine).
