# 🔬 Analisi dei lotti (FIFO / LIFO) {: #fifo-lots-analysis }

Quali acquisti compongono una posizione, dove sono detenuti e come si è comportato ciascuno? L'**Analisi dei lotti** risponde lotto per lotto: ogni acquisto apre un *lotto*, e ogni vendita chiude i lotti aperti nell'ordine del metodo che scegli.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-panel" alt="Il pannello Analisi dei lotti di un asset: i suoi avvisi ripiegati in alto, il grafico PMC / Prezzo di mercato con una bolla per lotto, e le barre del ciclo di vita e della custodia dei lotti sotto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🚪 Apri il pannello

1. Su una posizione, scegli **Analizza lotti** (il menu **⋮**, oppure facendo clic con il tasto destro).
2. Il pannello si apre sotto le posizioni, per i broker della pagina: il tuo filtro broker nella dashboard, il broker
   stesso nella sua pagina. La tabella delle posizioni e il suo grafico restano sullo schermo.
3. **Vedi asset** (↗) apre l'asset; **✕** chiude il pannello, così come il pulsante Indietro del browser.

Il pannello ha [cinque blocchi](lot-blocks.md): il grafico dei prezzi, la cronologia dei lotti, la tabella dei lotti, il confronto dei valori
e il dettaglio di un singolo lotto.

## ⚖️ FIFO o LIFO

Scegli il metodo nell'intestazione del pannello:

- **FIFO** (First-In, First-Out): una vendita chiude per primo il lotto aperto **più vecchio**. Il pannello si apre in FIFO.
- **LIFO** (Last-In, First-Out): prima il lotto aperto **più recente**, il metodo che la legge italiana indica per il
  regime fiscale dichiarativo ([Tassazione](../../../financial-theory/fundamentals/taxation.md#italy)).

I lotti sono gli stessi in entrambi i metodi, quindi i lotti selezionati restano selezionati. Ciò che cambia è quale lotto ciascuna vendita ha chiuso,
e i valori che ne derivano. Nell'arco di uno stesso giorno, gli acquisti contano prima delle vendite. La scelta non viene salvata.

!!! example "Una vendita, due metodi"

    Acquisti 10 azioni a gennaio a 100 € e 10 a giugno a 120 €, poi ne vendi 10 a settembre a 130 €. In FIFO la
    vendita chiude il lotto di gennaio: +300 €. In LIFO chiude il lotto di giugno: +100 €.

## 🎁 Premi nei lotti

Quando la posizione ha [**Premi**](../../../financial-theory/instruments/transaction-types/reward.md) (staking,
airdrop), l'intestazione mostra **Premi a parte** / **Premi nei lotti**:

- **Premi a parte**: ciascun premio apre un lotto a sé, al suo valore al momento della ricezione.
- **Premi nei lotti**: le unità di ciascun premio si uniscono, in proporzione, ai lotti detenuti il giorno prima, a costo zero. Ciascun lotto
  mostra quindi quanto sono realmente costate le sue unità, contando i premi che hanno prodotto.

Un premio che non ha un lotto a cui unirsi mantiene un lotto proprio, a costo zero, con una nota. La scelta non viene salvata e torna a
**Premi a parte** quando apri un altro asset o cambi i broker.

---

## 🔗 Come funzionano insieme i blocchi

- **Una sola selezione**: fai clic sulle bolle, sulle barre o sulle righe della tabella per selezionare i lotti; se non ne è selezionato nessuno, conta ogni lotto visibile.
  **Aperti / Chiusi**, nella cronologia, filtra ogni blocco.
- **Doppio clic per saltare**: da un indicatore del grafico ai lotti di quella transazione, da una barra della cronologia alla riga corrispondente della tabella,
  e viceversa.
- **Importi completi del broker**: su un broker di cui sei comproprietario, la tua quota non viene applicata qui, a differenza delle schede KPI e della vista Portafoglio.

🔗 **Teoria**: [Motore FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/index.md) ·
[Analisi dei lotti FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md) ·
[Abbinamento FIFO](../../../financial-theory/instruments/transaction-types/buy-sell.md#fifo-matching) ·
[Tassazione](../../../financial-theory/fundamentals/taxation.md)

---

## ⚠️ Quando il pannello ti avvisa

- **Un banner ripiegato** elenca ciò che manca (un tasso, un prezzo, un valore di acquisto), con, per ogni lotto interessato, un chip che ne individua la bolla. Per un tasso di cambio ha i pulsanti della dashboard: **Aggiungi coppia** o **Sincronizza tassi**. Elenca inoltre
  entrate e costi che nessun lotto ha potuto assorbire, come un dividendo pagato dopo che tutti i lotti erano stati venduti.
- **Un messaggio rosso** indica che le quantità o i trasferimenti di alcune transazioni non tornano, quindi i lotti non possono essere
  ricostruiti. Elenca ogni transazione da correggere, con **Vai alla transazione**. Nel frattempo il pannello nasconde i lotti e mantiene
  solo le linee **PMC** e il **Prezzo di mercato**.
- **Valutati al costo**: prima del primo prezzo dell'asset, i suoi lotti sono valutati a quanto sono costati, senza guadagno o
  perdita di mercato, e il banner indica quei giorni.

Ogni metodo ha il proprio banner: con lotti in due valute, un tasso può mancare in un metodo e non nell'altro. Correggi ciò che manca come per il
[banner di qualità dei dati](../index.md#data-quality-banner).

---

## 🔗 Correlati

- 🧩 **[I cinque blocchi](lot-blocks.md)** — ogni grafico e tabella del pannello
- 📋 **[Posizioni](holdings.md)** — le posizioni da cui si apre il pannello
