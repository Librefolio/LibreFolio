# 🧙 Come importare le transazioni

La **Procedura guidata di importazione** trasforma i report che scarichi dal tuo broker in transazioni. Controlli ciò che ha letto e risolvi i suoi dubbi; nulla viene salvato finché non premi **Salva tutto**.

---

## 🚀 Guida passo passo

1. Esporta un report delle transazioni dal tuo broker: la sua pagina in **[Broker supportati](../index.md)** indica quale file.
2. Nella pagina **[Transazioni](../../index.md)**, fai clic su **Importa** (:material-file-upload:).
3. Trascina il report nella procedura guidata, assegnalo al suo broker e segui i passaggi riportati di seguito.
4. Fai clic su **Importa N transazioni**: le righe si aprono nel workspace bulk, non ancora salvate.
5. Dagli un'ultima occhiata e fai clic su **Salva tutto**.

---

## 🧙 I passaggi della procedura guidata di importazione

Ci sono sempre quattro passaggi; gli altri compaiono solo quando i tuoi file ne hanno bisogno, e la barra di avanzamento mostra solo i passaggi dell'importazione corrente. Ogni pagina di passaggio termina con una barra verso il passaggio precedente e quello successivo.

### 📤 1 · Carica {: #wrong-broker }

Carica i tuoi report e assegna ciascuno al suo broker; un report caricato in precedenza può essere riutilizzato senza questo passaggio.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step1"
         alt="Importa transazioni al passaggio Carica, il primo di Carica, Seleziona file, Analizza e Revisione: l'area di rilascio per i report del broker e Avanti: Seleziona file">
</div>

→ **[Passaggio 1: Carica](upload.md)**

### 🗂️ 2 · Seleziona file

Spunta i report da importare, raggruppati per broker, e verifica il plugin che legge ciascuno.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step2"
         alt="Il passaggio Seleziona file: un pannello per broker, ciascuno con il report caricato, le colonne Plugin, Data e Stato e il pulsante Analizza">
</div>

→ **[Passaggio 2: Seleziona file](select-files.md)**

### 🧠 3 · Analizza

LibreFolio legge ogni riga e riassume ciò che ha trovato: transazioni, asset, problemi e probabili duplicati.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step3"
         alt="Il passaggio Analizza dopo un file: la barra di avanzamento, la riga del file con i suoi conteggi e il riepilogo di transazioni, asset da risolvere, problemi, campi da compilare e probabili duplicati">
</div>

→ **[Passaggio 3: Analizza](parse.md)**

### 🧩 Passaggi solo quando servono {: #only-when-needed }

**Unifica asset** quando lo stesso titolo compare con più di un nome o codice, **Correzioni** quando l'importatore ha registrato righe che non è riuscito a comprendere completamente, **Duplicati** quando lo stesso movimento è presente in due dei file che importi insieme.

<div class="lf-screenshot-carousel" data-carousel="import-extra-steps" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="brokers" data-name="import-wizard-assets-step" data-title="Unifica asset"
         alt="Procedura guidata di importazione — passaggio Unifica asset con un gruppo proposto">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="brokers" data-name="import-wizard-fix-step" data-title="Correzioni"
         alt="Procedura guidata di importazione — passaggio Correzioni con righe segnalate">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="brokers" data-name="import-wizard-duplicates-step" data-title="Duplicati"
         alt="Procedura guidata di importazione — passaggio Duplicati con una coppia tra file">
</div>

→ **[Passaggi che compaiono solo quando servono](extra-steps.md)**

### 📦 4 · Revisione {: #review }

Abbina ogni titolo alla tua libreria di asset, spunta le righe da importare, poi **Importa N transazioni**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step4-resolution"
         alt="Il passaggio Revisione con Risolvi asset aperto, 1 asset non risolto: una scheda per ogni titolo letto dal report, AAPL, TSLA e NVDA abbinati a un asset della libreria, UNETF con il campo di ricerca vuoto">
</div>

→ **[Passaggio 4: Revisione](review.md)**

### ⚖️ Allinea con la banca, quando serve

Per una banca i cui file riportano i saldi, LibreFolio li confronta con ciò che deterrà e propone le correzioni.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-gapfix-step"
         alt="Allinea con la banca per un set Danske Bank: le schede Punto di partenza, Dopo il divario e Controllo di fine periodo sopra due correzioni gap_fix, un Deposito e un Prelievo">
</div>

→ **[Allinea con la banca](align-with-the-bank.md)**

---

## 🧭 Prima importazione guidata {: #guided-first-import }

La prima volta che apri la procedura guidata, un fumetto guida ti accompagna:

- il suo **Passaggio N di M** conta solo i passaggi che vedi; i suggerimenti per i passaggi facoltativi attendono un'importazione
  che ne abbia bisogno;
- indica soltanto: non fa mai clic, non carica e non modifica al posto tuo;
- termina evidenziando **Salva tutto**, senza premerlo;
- **X** salta solo il suggerimento corrente.

Per rivederla, scegli **Ripeti al prossimo trigger** per la **Guida all'importazione** in
**[Impostazioni → Preferenze → Primo utilizzo e guide](../../../settings/preferences.md#onboarding-and-guides)**: inizierà con la tua prossima importazione.

---

## 🔗 Voci correlate

- 🏦 **[Broker supportati](../index.md)** — quale file esportare
- 🛠️ **[Dettagli interni della procedura guidata di importazione](../../../../developer/frontend/components/features/import-wizard.md)** — per gli sviluppatori
