# ⚙️ Impostazioni

Il pannello Impostazioni di LibreFolio ti consente di personalizzare l'applicazione e, se sei un amministratore, di gestire la configurazione globale.

<div class="lf-screenshot-carousel" data-carousel="settings-tabs" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="settings" data-name="profile" data-title="Profilo"
         alt="La scheda Profilo, bloccata: l'avatar, i campi Nome utente ed Email, la data di creazione dell'account e il blocco Sicurezza con Cambia password ed Elimina account">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="user-preferences" data-title="Preferenze"
         alt="La scheda Preferenze: Visualizzazione, Valuta, Aspetto e Introduzione a sinistra, poi Lingua, Valuta predefinita, Tema, Forma della linea e la scheda Introduzione e guide">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="plugins" data-title="Plugin"
         alt="La scheda Plugin: il menu delle famiglie a sinistra, il campo di ricerca e le fonti di ogni famiglia">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="about" data-title="Informazioni"
         alt="La scheda Informazioni: il logo e la versione di LibreFolio, la descrizione del progetto e le schede Sito web ufficiale, Repository GitHub e Licenza">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="global-settings" data-title="Amministrazione"
         alt="Impostazioni globali, la prima scheda di Amministrazione: le categorie a sinistra, ogni impostazione con il suo valore">
</div>

Tutti gli utenti hanno quattro schede; gli amministratori hanno anche il gruppo **Amministrazione**, che raccoglie le schede dell'istanza:

- 👤 **[Profilo](profile/index.md)** — Nome utente, email, avatar, password ed eliminazione dell'account.
- 🎛️ **[Preferenze](preferences.md)** — Lingua, valuta di base e tema.
- 🧩 **[Plugin](plugins/index.md)** — Cosa richiedono le fonti dei prezzi e dei tassi di cambio: le tue preferenze di ricerca e le impostazioni dell'istanza, che solo gli amministratori modificano.
- ℹ️ **[Informazioni](about/index.md)** — Informazioni sulla licenza, numeri di versione, plugin installati e changelog integrato nell'app.
- 🗂️ **Amministrazione** — Le schede dell'istanza, solo per gli amministratori, sulla destra della barra, su schermi ampi:
    - ⚙️ **[Impostazioni globali](../../admin/settings/index.md)** — Configurazione a livello di istanza, che si applica a ogni utente.
    - 👥 **[Utenti](../../admin/users/index.md)** — Gli account dell'istanza, gli inviti e i link per reimpostare la password.
    - 💾 **[Backup](../../admin/backup_restore/create_app.md#settings-backup)** — I dati dell'intera istanza in un unico archivio, creato e scaricato dall'app.
    - ✉️ **[Email](../../admin/email/email_tab.md#email-tab)** — Se LibreFolio può inviare email e consente di inviare un'email di prova.
    - 🛡️ **Sicurezza** — Come è configurata l'istanza, e cosa richiede attenzione per primo: vedi «Sicurezza» in [Impostazioni globali](../../admin/settings/index.md).

---

## 🗂️ Il gruppo Amministrazione {: #administration }

Solo gli amministratori hanno questo gruppo. Fai clic su **Amministrazione** per aprire la sua prima scheda, **Impostazioni globali**: sotto la prima riga compare quindi una seconda riga di schede, con **Impostazioni globali**, **Utenti**, **Backup**, **Email** e **Sicurezza**. Facendo di nuovo clic su **Amministrazione** mentre una di queste schede è aperta, resti su quella scheda.

- 👤 **Non sei un amministratore?** Non hai **Amministrazione**: le tue schede terminano con **Informazioni**. Un link a una delle schede di amministrazione apre invece il tuo **Profilo**. Le impostazioni dell'istanza si applicano comunque a te: le modifica il tuo amministratore.
- 🔢 **Un numero sulla scheda Sicurezza**, ripetuto su **Amministrazione**, indica quanti elementi i controlli di sicurezza dell'istanza chiedono a un amministratore di esaminare.
- 🔗 **Ogni scheda ha il suo indirizzo**, che puoi salvare tra i segnalibri o condividere: `/settings/profile`, `/settings/preferences`, `/settings/plugins`, `/settings/about` e, per gli amministratori, `/settings/admin/global`, `/settings/admin/users` e le altre schede del gruppo. L'indirizzo segue la scheda che apri, e **Indietro** torna alla scheda di prima. Un indirizzo che l'app non conosce apre la prima scheda.
- 📱 **Su un telefono**, le schede mostrano solo le rispettive icone e il titolo sopra di esse riporta il nome della scheda aperta.

## ↔️ Quando le schede non ci stanno {: #tabs-overflow }

In una finestra stretta, o in una lingua con nomi più lunghi come il francese o lo spagnolo, una riga di schede può essere più larga del pannello. La riga scorre quindi lateralmente e sfuma su ciascun lato dove sono nascoste altre schede. Quando apri una scheda, ridimensioni la finestra o cambi la lingua, la riga scorre in modo che la scheda aperta sia visibile per intero.

---

## 🔗 Vedi anche

- 🏦 **[Broker](../brokers/index.md)** — Gestisci i tuoi conti broker
- 👥 **[Multiutente e condivisione](../brokers/sharing.md)** — Invita collaboratori e gestisci gli accessi
