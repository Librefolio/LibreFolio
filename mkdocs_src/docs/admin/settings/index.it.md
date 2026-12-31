# ⚙️ Impostazioni globali

Le impostazioni globali si applicano all'intera istanza e a ogni utente. Risiedono nel database.

Solo gli amministratori hanno la scheda per vederle e modificarle. Non sono segrete: l'app le legge per ogni utente connesso (il limite di caricamento, i valori predefiniti delle [Preferenze](../../user/settings/preferences.md)…) e qualsiasi utente connesso può leggerle tramite l'API.

Alcune hanno una variabile nel file `.env` che le fissa o ha la precedenza: ogni impostazione lo indica in [Cosa fa ogni impostazione](what_each_setting.md).

---

## ✏️ Modificare un'impostazione {: #change }

Sblocca la scheda, modifica, salva.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="global-settings" alt="Impostazioni globali, scheda bloccata: le categorie a sinistra, ogni impostazione con il suo valore, poi lo stato dello scheduler, la sua pianificazione e le cache del server"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Modificare un'impostazione](change.md)

## 📋 Cosa fa ogni impostazione {: #what-each-setting }

Ogni impostazione, il suo valore predefinito e quando cambiarla.

➡️ [Cosa fa ogni impostazione](what_each_setting.md)

## 🚪 Chi può registrarsi {: #who-can-sign-up }

**Aperta**, **Su invito** o **Chiusa**, e l'avviso di un'istanza aperta.

➡️ [Chi può registrarsi](registration.md)

## 🕐 Scheduler dei dati di mercato {: #scheduler }

Gli aggiornamenti automatici di prezzi, tassi e profili, la loro pianificazione e il loro log.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="scheduler-config" alt="La finestra Configurazione della pianificazione: l'orologio UTC del server, il fuso orario, l'intervallo di aggiornamento, gli orari e i giorni di sincronizzazione e l'orizzonte di lookback"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Scheduler dei dati di mercato](scheduler.md)

## ⏸️ Pause dei provider {: #about-provider-pauses }

Cosa succede quando un provider risponde «troppe richieste».

➡️ [Pause dei provider](provider_pauses.md)

## 🗄️ Cache del server {: #about-server-caches }

Le risposte dei provider e i risultati tenuti in memoria, e come svuotarli.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="cache-panel" alt="Il pannello Stato della cache: ogni cache con la sua dimensione rispetto al massimo, la sua durata e un pulsante Svuota, sotto Aggiorna e Svuota tutto"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Cache del server](server_caches.md)

## 🛡️ Sicurezza {: #security }

I controlli della configurazione dell'istanza.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="security" alt="La scheda Sicurezza: i rilevamenti, poi i controlli superati"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Sicurezza](security_tab.md)

---

## 🗂️ Impostazioni › Amministrazione {: #administration }

**Dove:** **Impostazioni** (icona a ingranaggio nella barra laterale) › **Amministrazione**, all'estremità destra della barra delle schede su uno schermo largo. Solo gli amministratori hanno il gruppo.
Fai clic su **Amministrazione**: apre **Impostazioni globali** e una seconda riga di schede sotto la prima.

| Scheda | A cosa serve |
|---|---|
| ⚙️ **Impostazioni globali** | Le impostazioni di questa pagina |
| 👥 **Utenti** | Gli account, gli inviti e i link di reimpostazione della password: [Utenti e inviti](../users/index.md) |
| 💾 **Backup** | L'intera istanza in un unico archivio e il suo ripristino: [Backup, ripristino e spostamento](../backup_restore/index.md); per crearne uno dall'app, parti dalla [guida rapida](../backup_restore/index.md#quick-start) |
| ✉️ **Email** | Se LibreFolio può inviare email e un'email di prova: [Email](../email/index.md) |
| 🛡️ **Sicurezza** | Come è configurata l'istanza e cosa richiede la tua attenzione: [Sicurezza](security_tab.md#security-tab) |

- 👤 Un utente che non è amministratore non ha né il gruppo né le sue schede: le sue **Impostazioni** terminano con **Informazioni** e un link a una scheda del gruppo apre il suo **Profilo**.
- 🔁 Fai clic su **Amministrazione** mentre una delle sue schede è aperta: quella scheda resta aperta.
- 🔗 Ogni scheda ha il proprio indirizzo, per un segnalibro o un link: `/settings/admin/global`, `/settings/admin/users`, `/settings/admin/backup`, `/settings/admin/email`, `/settings/admin/security`; `/settings/admin` apre la prima scheda del gruppo. L'indirizzo segue la scheda aperta e **Indietro** torna alla precedente.
- 🔢 Un numero su **Sicurezza**, ripetuto su **Amministrazione**, conta gli errori e gli avvisi dei [controlli di sicurezza](security_tab.md#security-tab).
- 📱 Su un telefono, le schede mostrano solo le icone; il titolo della pagina indica la scheda aperta.

### 🟠 Pallini e numeri: che cosa guardare {: #attention }

Senza messaggi, LibreFolio segnala alcune cose che un amministratore dovrebbe guardare: un pallino o un numero su **Impostazioni** nella barra laterale, poi sulla scheda e sulla sezione da aprire.

| Che cosa è successo | Dove guardare |
|---|---|
| Un job dei dati di mercato è fallito tre giri di fila o più | **Impostazioni globali** › **Job di aggiornamento** |
| Lo spazio usato supera il 90 % del limite | **Impostazioni globali** › **Memoria** |
| Un ripristino è stato annullato | **Backup** |
| Nessun backup integro da più di 30 giorni, o nessuno rimasto dopo che un ripristino ha fatto posto | **Backup** |

- 👁️ Aperto quel punto, i suoi pallini si spengono, per te, su ogni dispositivo. Gli altri amministratori tengono i loro.
- 🔁 Tornano per qualcosa di nuovo: un altro ripristino annullato, fallimenti che ricominciano dopo un giro finito bene, lo spazio di nuovo sopra la soglia dopo essere sceso sotto, o altri 30 giorni senza un backup.
- 🛡️ Il numero dei controlli di sicurezza è diverso: resta finché non sono risolti.

---

## 🔗 Correlati {: #related }

- 📝 **[Variabili d'ambiente](../configuration/index.md)** — Le impostazioni che risiedono invece nel file `.env`
- 👥 **[Utenti e inviti](../users/index.md)** — Gli account dell'istanza, gli inviti e i link di reimpostazione della password
- 👤 **[Preferenze utente](../../user/settings/preferences.md)** — Cosa può cambiare ogni utente per sé
- 🧑‍💻 Per gli sviluppatori: **[Sistema delle impostazioni](../../developer/architecture/settings/index.md)**,
  **[Registro delle cache](../../developer/architecture/settings_cache.md)**,
  **[Scheduler dei dati di mercato](../../developer/backend/scheduler/index.md)** e
  **[Controlli di configurazione](../../developer/architecture/security/configuration-checks.md#configuration-checks)**
