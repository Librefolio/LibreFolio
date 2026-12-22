# 📜 Modale Changelog {: #changelog-modal }

Il **modale del changelog** mostra cosa è cambiato in ogni release di LibreFolio, nella lingua della tua interfaccia. Aprilo
dal **numero di versione in fondo alla barra laterale**, su qualsiasi pagina, oppure dall'**etichetta della versione sotto il titolo** della
scheda [Informazioni su](index.md).

<div class="lf-screenshot-carousel" data-carousel="changelog-modal" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="settings" data-name="changelog-modal" data-title="Versioni"
         alt="Modale changelog con release espandibili e ricerca">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="changelog-modal-search" data-title="Ricerca"
         alt="Ricerca nel modale changelog che apre le sezioni corrispondenti">
</div>

- Solo la release più recente si apre all'inizio; anche le sue sezioni e sottosezioni si possono comprimere. **Espandi tutto** e
  **Comprimi tutto** le aprono o le chiudono tutte.
- Un chip di versione in alto espande quella release e scorre fino a essa.
- La ricerca apre le sezioni corrispondenti; un chip di risultato salta al punto esatto.
- Una release non ancora tradotta compare in inglese, contrassegnata da **Non ancora tradotto**. Un link apre il file del changelog su
  GitHub.

---

## 🔄 Controllo degli aggiornamenti {: #checking-for-updates }

L'intestazione del modale ha un pulsante **Verifica aggiornamenti**: confronta la versione in esecuzione qui con l'ultima
release **stabile** su GitHub, riletta di nuovo anziché presa dalla memoria oraria del controllo automatico. A interrogare GitHub è la tua istanza, non il tuo browser.

Quando un amministratore ha disattivato il [controllo automatico](../../../admin/settings/what_each_setting.md#setting-check-for-a-new-version), solo gli amministratori vedono il pulsante.

Una release
conta solo quando la sua immagine Docker è sul registry, quindi una release ancora in fase di build non viene ancora proposta
([Notifiche di aggiornamento](../../../admin/index.md#update-notifications)).

Un controllo avviato da qui ti dice sempre com'è andata:

- Se LibreFolio è **aggiornato**, compare un toast di conferma, con la versione rilevata online.
- Se GitHub **non ha alcuna release stabile**, o l'**immagine Docker di una release più recente non è ancora disponibile**,
  un avviso lo segnala.
- Se il controllo **fallisce**, per esempio quando GitHub o il registry non sono raggiungibili, un errore ti chiede di riprovare.
  Un controllo fallito non riporta mai che sei aggiornato.
- Se esiste una release più recente e sei un **amministratore**, il modale **Nuova versione disponibile** si apre sopra il
  changelog, con **Come aggiornare** (la [guida all'aggiornamento](../../installation.md#updating)) e **Note di rilascio su
  GitHub**.

    <div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
        <img class="gallery-img" data-category="auth" data-name="update-available-modal" alt="La finestra Nuova versione disponibile sopra la Dashboard, come all'accesso: la versione in esecuzione e quella nuova affiancate, Come aggiornare, Note di rilascio su GitHub, Salta questa versione e Ricordamelo dopo">
    </div>

    **Ricordamelo dopo** lo fa ricomparire al prossimo accesso; **Salta questa versione** impedisce al controllo automatico di
    avvisare di nuovo per quella release, mentre un controllo avviato da qui la mostra comunque. Anche per gli amministratori viene eseguito
    automaticamente un controllo all'accesso ([Notifiche di aggiornamento](../../../admin/index.md#update-notifications)).
- Se esiste una release più recente e **non sei un amministratore**, la finestra **Aggiornamento disponibile — contatta un amministratore**
  elenca gli amministratori dell'istanza, così sai a chi rivolgerti. I loro indirizzi email, quando disponibili, sono accompagnati da un
  link mailto e da un pulsante di copia. Per gli utenti non amministratori non viene mai eseguito automaticamente il controllo.

---

## ✨ Novità dopo un aggiornamento {: #whats-new }

Quando LibreFolio è stato aggiornato dalla tua ultima visita, la volta successiva che lo apri una finestra **Novità di LibreFolio**
mostra la parte del changelog relativa a ogni versione rilasciata dopo l'ultima che hai visto.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="whats-new-modal" alt="La finestra Novità di LibreFolio con la parte del changelog della nuova versione, Tutte le note di rilascio e Ho capito">
</div>

- Ogni parte è nella lingua della tua interfaccia quando la sua traduzione è pronta; altrimenti è in inglese,
  contrassegnata da **Non ancora tradotto**, come nel changelog.
- **Tutte le note di rilascio** apre il changelog completo su GitHub, in una nuova scheda.
- **Ho capito** chiude la finestra, e così fanno anche <kbd>Esc</kbd> e un clic all'esterno della finestra. Non si ripresenta
  fino al prossimo aggiornamento. Se LibreFolio non riesce a registrare che l'hai chiusa, per esempio perché
  la connessione è caduta, la finestra si ripresenta la volta successiva che apri LibreFolio.
- Attende che non ci sia aperta nessuna guida né nessun'altra finestra, e compare prima del
  [popup delle donazioni](support.md#donation-popup) e dell'avviso di aggiornamento.
- Un nuovo account non la vede mai: parte con la versione con cui è stato creato.

??? info "Dati da una versione precedente"

    Un account creato prima dell'introduzione di questa finestra non ha un'ultima versione visualizzata: la finestra mostra la parte relativa alla versione in esecuzione.

---

## 🔗 Correlati

- ℹ️ **[Informazioni su](index.md)** — Versione, licenza e informazioni di sistema
- 🔔 **[Notifiche di aggiornamento](../../../admin/index.md#update-notifications)** — Il controllo automatico, per gli amministratori
