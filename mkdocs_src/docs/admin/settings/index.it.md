# ⚙️ Impostazioni globali

Le impostazioni globali si applicano all'intera istanza e a ogni utente. Risiedono nel database.
Solo gli amministratori hanno la scheda per vederle e modificarle. Non sono segrete: l'app le legge per ogni utente connesso (il limite di caricamento, i valori predefiniti delle [Preferenze](../../user/settings/preferences.md)…) e qualsiasi utente connesso può leggerle tramite l'API.

Alcune hanno una variabile nel file `.env` che le fissa o ha la precedenza: ogni impostazione lo indica in [Cosa fa ogni impostazione](what_each_setting.md).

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

---

## 🔗 Correlati {: #related }

- 📝 **[Variabili d'ambiente](../configuration/index.md)** — Le impostazioni che risiedono invece nel file `.env`
- 👥 **[Utenti e inviti](../users/index.md)** — Gli account dell'istanza, gli inviti e i link di reimpostazione della password
- 👤 **[Preferenze utente](../../user/settings/preferences.md)** — Cosa può cambiare ogni utente per sé
- 🧑‍💻 Per gli sviluppatori: **[Sistema delle impostazioni](../../developer/architecture/settings/index.md)**,
  **[Registro delle cache](../../developer/architecture/settings_cache.md)**,
  **[Scheduler dei dati di mercato](../../developer/backend/scheduler/index.md)** e
  **[Controlli di configurazione](../../developer/architecture/security/configuration-checks.md#configuration-checks)**
