# 🧙 Come importare le transazioni

La **Procedura guidata di importazione** trasforma i report che scarichi dal tuo broker in transazioni. Controlli ciò che ha letto e risolvi i suoi dubbi; nulla viene salvato finché non premi **Salva tutto**.

---

## 🚀 Guida passo passo

1. Esporta un report delle transazioni dal tuo broker: la sua pagina in **[Broker supportati](../index.md)** indica quale file.
2. Nella pagina **[Transazioni](../../index.md)**, fai clic su **Importa** (:material-file-upload:).
3. Trascina il report nella procedura guidata, assegnalo al suo broker e segui i passaggi riportati di seguito.
4. Fai clic su **Importa N transazioni**: le righe si aprono nel workspace bulk, non ancora salvate.
5. Dagli un'ultima occhiata e fai clic su **Salva tutto**.

<div class="lf-screenshot-carousel" data-carousel="carousel-import-wizard" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="brokers" data-name="import-modal" data-title="📥 Finestra modale di importazione rapida" alt="Finestra modale di importazione rapida">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="brokers" data-name="import-wizard-step1" data-title="🧙 Passaggio 1: Carica il file del report" alt="Passaggio 1 della procedura guidata">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="brokers" data-name="import-wizard-step2" data-title="⚙️ Passaggio 2: Seleziona file e parser" alt="Passaggio 2 della procedura guidata">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="brokers" data-name="import-wizard-step3" data-title="🧠 Passaggio 3: Analisi e parsing" alt="Passaggio 3 della procedura guidata">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="brokers" data-name="import-wizard-step4-resolution" data-title="🗂️ Risoluzione asset" alt="Risoluzione asset">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="brokers" data-name="import-wizard-duplicate" data-title="⚠️ Rilevamento duplicati" alt="Rilevamento duplicati">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="brokers" data-name="import-bulk-staging" data-title="📦 Passaggio 4: Rivedi e importa" alt="Rivedi e importa">
</div>

---

## 🧙 I passaggi della procedura guidata di importazione

Ci sono sempre quattro passaggi; gli altri compaiono solo quando i tuoi file ne hanno bisogno, e la barra di avanzamento mostra solo i passaggi dell'importazione corrente.

| Passaggio | Quando lo vedi |
| :--- | :--- |
| 1 · **[Carica](upload.md){: #wrong-broker }** | Sempre |
| 2 · **[Seleziona file](select-files.md)** | Sempre |
| 3 · **[Analizza](parse.md)** | Sempre |
| 🧬 **[Unifica asset](extra-steps.md){: #only-when-needed }** | Lo stesso titolo compare con più di un nome o codice |
| 🔧 **[Correzioni](extra-steps.md)** | L'importatore ha registrato righe che non è riuscito a comprendere completamente |
| 🧹 **[Duplicati](extra-steps.md)** | Lo stesso movimento è presente in due dei file che importi insieme |
| 4 · **[Revisione](review.md){: #review }** | Sempre |
| ⚖️ **[Allinea con la banca](review.md)** | Solo per i set di report, quando i dati della banca differiscono da quelli di LibreFolio |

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
