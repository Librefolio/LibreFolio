# 🖱️ Fare un backup da Impostazioni › Amministrazione › Backup {: #settings-backup }

La scheda **Backup dell'istanza** crea l'archivio sul server e lo consegna al tuo browser. Solo gli amministratori hanno la scheda **Backup**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="backup-create" alt="Impostazioni, Amministrazione, scheda Backup: la scheda Backup dell'istanza con i tipi In chiaro e Sicuro e il pulsante Crea backup" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ⬇️ Eseguirlo {: #make-it }

1. Apri **Impostazioni › Amministrazione › Backup**, sezione **Backup dell'istanza**.
2. Scegli il tipo: **In chiaro** (predefinito), un semplice `.zip` che chiunque abbia il file può leggere; oppure **Sicuro**, un `.lfbk` che solo la tua password apre e che contiene anche le chiavi dei provider di dati ([Backup protetti](secure.md#secure)).
3. Per un backup protetto, digita la password in **Password del backup** e di nuovo in **Ripeti la password**. L'indicatore sotto il primo campo elenca mentre digiti le regole della password di un account; **Crea backup** resta disabilitato finché i due campi sono diversi.
4. Fai clic su **Crea backup**. I campi della password si svuotano subito e la scheda segue il backup fase per fase.
5. Quando appare **Backup pronto**, fai clic su **Scarica**.

Il browser salva `librefolio-backup-20261015-121500.zip` (data e ora di avvio, in UTC), oppure `.lfbk` per un backup protetto.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="backup-ready" alt="La scheda Backup in Backup pronto: nome, dimensione e data dell'archivio, con i pulsanti Scarica ed Elimina dal server" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- 🔑 **Conserva la password di un backup protetto** in un gestore di password, separatamente dall'archivio: LibreFolio non ne conserva copia e, senza di essa, nessuno apre l'archivio, te compreso.
- 💾 Una copia resta sul server, in [Backup conservati sul server](kept.md#kept-backups), finché non la elimini o la [pulizia automatica](kept.md#backup-cleanup) non la rimuove: scaricala da lì anche più tardi. **Elimina dal server** la rimuove subito; **Crea un nuovo backup** ne avvia un altro.
- 💽 Una copia sullo stesso disco dei dati non è un vero backup: conservala altrove ([Tenere le copie fuori dal server](off_server.md#keep-copies)).

---

## ⚠️ Avvisi e un backup già in corso {: #warnings }

- ⚠️ **Backup completato, con avvisi**: il database ha riferimenti interrotti ed è stato archiviato così com'è; oppure alcuni file sono stati esclusi; oppure, per un backup protetto, non è stato possibile usare la chiave dell'istanza ([Creare un backup protetto](../backup_moving.md#secure-problems)). L'archivio viene comunque scritto: leggi gli avvisi prima di affidarti a esso.
- 🩺 **Il database non ha superato il controllo d'integrità**, tre copie su tre: qualcosa nel database è danneggiato. Questo backup non resta sul server, così non prende mai il posto di uno integro. Scaricalo entro un'ora, prima che LibreFolio si riavvii: può contenere i tuoi dati più recenti. Cosa fare poi: [Un database danneggiato](damaged_database.md#damaged-database).
- 🚦 **È in corso un altro backup**, dall'app o dalla riga di comando: la scheda lo indica; riprova quando termina.

??? info "🔄 Cosa fa la scheda con un backup già in corso"

    | Backup in corso | La scheda |
    | --- | --- |
    | In chiaro, avviato da questa o da un'altra scheda dell'app, la cui risposta non è mai arrivata (connessione caduta all'avvio) | Non perso: il successivo **Crea backup** lo trova, lo segue e ne offre il download |
    | Protetto, non avviato da questa scheda | Mai seguito: solo la sua password apre l'archivio. La scheda indica che è in corso un altro backup |
    | Qualsiasi, mentre la scheda offre già un archivio | Continua a offrire il proprio e si limita a indicare che è in corso un altro backup |
    | Avviato dalla riga di comando | Non seguito: il suo archivio va altrove |

    La scheda non dice mai quale backup è in corso: lo fa la console del browser (id e origine).

---

<nav class="lf-step-nav" markdown>
[← Panoramica](index.md){ .lf-step-nav__prev }
[2. Verificare un backup →](check.md){ .lf-step-nav__next }
</nav>
