# ![](../../../static/icons/transactions/dividend.png){: width="32" style="vertical-align: middle;" } Dividendi e Interessi ![](../../../static/icons/transactions/interest.png){: width="32" style="vertical-align: middle;" }

<div class="screenshot-container">
    <img class="gallery-img" data-category="transactions" data-name="form-modal-dividend" alt="Modulo della transazione — DIVIDEND">
</div>

I **dividendi** e gli **interessi** rappresentano il rendimento generato dagli asset del tuo portafoglio. Sono pagamenti in liquidità ricevuti senza vendere l'asset sottostante.

---

## 🔑 Proprietà principali

| Proprietà | Dividendo | Interesse |
|----------|----------|----------|
| **Codice** | `DIVIDEND` | `INTEREST` |
| **Effetto sulla liquidità** | ⬆️ Aumenta il saldo | ⬆️ Aumenta il saldo |
| **Effetto sull'asset** | — (quantità invariata) | — (capitale invariato) |
| **Evento fiscale** | Sì (reddito imponibile) | Sì (reddito imponibile) |

---

## 💡 Quando utilizzarle

Usa queste transazioni quando sul conto del tuo broker arriva liquidità come rendimento di un asset:

- **Dividendo**: reddito da partecipazioni azionarie (azioni, ETF a distribuzione).
- **Interesse**: reddito da strumenti a reddito fisso (obbligazioni, conti di risparmio, prestiti P2P, crowdfunding).

*Non usarle per il rimborso del capitale (ad es. la liquidazione di un'obbligazione alla scadenza).* Un rendimento pagato in **unità di un asset** invece che in liquidità (staking, airdrop) è una [Ricompensa](reward.md).

---

## 💰 I dividendi nel dettaglio

### Evento vs Transazione

| Concetto | Evento dividendo | Transazione dividendo |
|---------|---------------|---------------------|
| **Ambito** | Globale — influisce sul prezzo dell'asset | Personale — influisce sul tuo portafoglio |
| **Esempio** | "Apple ha dichiarato $0.25 per azione" | "Ho ricevuto $12.50 dalle mie 50 azioni" |
| **Registrato da** | Provider o manualmente (editor dati) | Report del broker (import BRIM) |
| **Impatto sul grafico** | Marcatore a triangolo (▲) sul grafico dei prezzi | Non visibile sul grafico |

### Importo del dividendo

L'importo ricevuto dipende dal numero di azioni possedute alla **data di registrazione**:

$$
\text{Dividend Received} = \text{Shares Held} \times \text{Dividend per Share}
$$

### Ritenuta fiscale

Molte giurisdizioni applicano una **ritenuta fiscale** sui dividendi — soprattutto per le azioni estere. L'imposta viene trattenuta alla fonte:

$$
\text{Net Dividend} = \text{Gross Dividend} \times (1 - \tau_{withholding})
$$

L'importo trattenuto viene in genere registrato in LibreFolio come transazione `TAX` separata, mantenendo distinti il dividendo lordo e la trattenuta fiscale ai fini della rendicontazione.

---

## 📈 Fonti di reddito da interessi

| Fonte | Descrizione | Frequenza |
|--------|-------------|-----------|
| **Cedole obbligazionarie** | Pagamenti a tasso fisso o variabile | Semestrale / Annuale |
| **Interessi sul risparmio** | Interessi sui depositi in liquidità | Mensile / Trimestrale |
| **Rimborsi di prestiti P2P** | Quota interessi dei rimborsi dei prestiti | Mensile |
| **Rendimenti da crowdfunding** | Rendimenti a tasso fisso sui progetti | Variabile |

!!! tip "Teoria e formule"

    Per la matematica della maturazione degli interessi (semplice vs composto, convenzioni di conteggio dei giorni, metriche di rendimento), vedi:

    - **[📈 Eventi sugli interessi](../asset-events/interest.md)** — Meccanica della maturazione e impatto sul prezzo
    - **[📅 Convenzioni di conteggio dei giorni](../../fundamentals/day-count.md)** — Come vengono calcolati i periodi di interesse

---

## 🔗 Correlati

- 💰 **[Eventi sui dividendi](../asset-events/dividend.md)** — Come i dividendi influiscono sui prezzi degli asset
- 📈 **[Eventi sugli interessi](../asset-events/interest.md)** — Meccanica della maturazione e delle cedole
- 🔬 **[Analisi dei lotti FIFO](../../technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/income-allocation.md#income-allocation-across-lots)** — Come il reddito viene allocato pro-rata tra i lotti aperti
- 💰 **[Tassazione](../../fundamentals/taxation.md)** — Trattamento fiscale dei rendimenti
- 🏛️ **[Obbligazioni](../asset-types/bonds.md)** — Il principale asset che genera interessi
- 📈 **[Azioni](../asset-types/stocks.md)** — La principale classe di asset che paga dividendi
