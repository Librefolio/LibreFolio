# 📜 Finestra modale del changelog {: #changelog-modal }

La **finestra modale del changelog** integrata nell'app mostra il changelog incluso in LibreFolio, nella lingua della tua interfaccia. Puoi aprirla da due punti:

- il **numero di versione in fondo alla barra laterale** (in qualsiasi pagina), e
- l'**etichetta della versione subito sotto il titolo di questa pagina Informazioni** (Impostazioni → Informazioni).

Ogni rilascio è mostrato nella tua lingua quando la sua traduzione è disponibile; un rilascio non ancora tradotto compare in inglese, contrassegnato da una piccola etichetta **Non ancora tradotto**.

- Un **pannello richiudibile per ogni rilascio** — solo il rilascio più recente è aperto all'inizio; anche le sezioni e le sottosezioni si richiudono.
- Un **indice delle versioni** a chip nella parte superiore: cliccando su una versione questa si espande e la pagina scorre direttamente fin lì.
- Una **casella di ricerca** che scende nei pannelli richiusi: le sezioni corrispondenti si aprono automaticamente e i chip dei risultati, cliccabili, portano al punto esatto.
<div class="screenshot-container" style="max-width: 620px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="changelog-modal-search" alt="Ricerca nella modale del changelog che apre i pannelli corrispondenti">
</div>

- Pulsanti **Espandi tutto / Comprimi tutto** e un link al file del changelog su GitHub.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="changelog-modal" alt="Modale del changelog con rilasci richiudibili e ricerca">
</div>

---

## 🔄 Verifica degli aggiornamenti

L'intestazione della modale ha anche un pulsante **Verifica aggiornamenti**. Chiede al server quale versione è
in esecuzione, rilegge da GitHub l'ultimo rilascio **stabile** (invece di riutilizzare il risultato
che il controllo automatico conserva per un'ora) e confronta i due. Un rilascio più recente conta solo
quando la sua immagine Docker è disponibile sul registry, quindi un rilascio la cui build è ancora in corso
non viene ancora proposto — vedi [Notifiche di aggiornamento](../../../admin/index.md#update-notifications).

Una verifica avviata da qui ti dice sempre com'è andata:

- Se LibreFolio è **aggiornato**, compare un toast di conferma con la versione rilevata online.
- Se GitHub **non ha alcun rilascio stabile**, o se l'**immagine Docker di un rilascio più recente non è ancora disponibile**,
  un avviso lo segnala.
- Se la verifica **fallisce** — per esempio quando GitHub o il registry non sono raggiungibili — un errore
  ti chiede di riprovare. Una verifica fallita non riporta mai che sei aggiornato.
- Se esiste un rilascio più recente e sei un **amministratore**, la modale **Nuova versione disponibile** si apre
  subito, sopra il changelog: versione corrente e ultima versione affiancate, con **Come aggiornare**
  (la [guida all'aggiornamento](../../installation.md#updating)) e **Note di rilascio su GitHub**. Puoi
  chiuderla con **Ricordamelo più tardi** (te lo ricorderemo al prossimo accesso) oppure
  **Salta questa versione** (il controllo automatico non chiederà più nulla per quel rilascio; una verifica avviata
  da qui lo mostra comunque). Gli amministratori vengono anche verificati automaticamente all'accesso — vedi
  [Notifiche di aggiornamento](../../../admin/index.md#update-notifications) per il flusso lato amministratore.
- Se esiste un rilascio più recente e **non sei un amministratore**, la finestra
  **Aggiornamento disponibile — contatta un amministratore** elenca gli **amministratori** dell'istanza — con gli
  indirizzi e-mail quando disponibili, ciascuno con un link mailto e un pulsante di copia — così sai a chi
  chiedere l'aggiornamento. Gli utenti non amministratori non vengono mai verificati automaticamente.

---

## ✨ Cosa c'è di nuovo dopo un aggiornamento {: #whats-new }

Quando LibreFolio è stato aggiornato dopo la tua ultima visita, la volta successiva che lo apri una
finestra **Novità in LibreFolio** mostra cosa è cambiato: la parte del changelog relativa a ogni versione
rilasciata dopo l'ultima versione che hai visto. Se il tuo account è stato creato prima di questo intervallo, mostra la parte
relativa alla versione attualmente in esecuzione.

- Ogni parte è nella lingua della tua interfaccia quando la traduzione è pronta; altrimenti è in inglese,
  contrassegnata da **Non ancora tradotto**, come nel changelog.
- **Changelog completo** apre il changelog completo su GitHub, in una nuova scheda.
- **Ho capito** chiude la finestra, e così fanno <kbd>Esc</kbd> e un clic all'esterno. Non ricompare
  fino al prossimo aggiornamento. Se LibreFolio non riesce a registrare che l'hai chiusa, per esempio perché
  la connessione è caduta, la finestra ricompare la volta successiva che apri LibreFolio.
- Attende che non ci siano guide né altre finestre aperte, e viene prima del
  [popup delle donazioni](support.md#donation-popup) e dell'avviso di aggiornamento.
- Un account nuovo non la vede mai: parte dalla versione con cui è stato creato.
