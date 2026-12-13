# 📉 Quanto può fare male? {: #how-much-can-it-hurt }

Quanto potresti perdere e quanto è già andata male? Ogni valore qui rappresenta qualcosa che il tuo portafoglio ha realmente attraversato nel periodo; depositi e prelievi non contano come guadagni o perdite.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="Il blocco Quanto può fare male?: le schede Un brutto giorno, Trenta brutti giorni e La caduta peggiore, ciascuna con il suo importo, e le relative righe di dettaglio (il giorno peggiore e quando, i 30 giorni peggiori e quando, le date della caduta peggiore e quanto è durata, recupero necessario, Drawdown a rischio, Media oltre la soglia, Indice di Ulcer); poi Tempo trascorso sotto il picco e la Distribuzione dei rendimenti giornalieri con la soglia VaR" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Un brutto giorno**, **Trenta brutti giorni** — la tua perdita media nel 5% peggiore dei giorni, o dei periodi di 30 giorni → [VaR condizionale](../../../financial-theory/technical-analysis/risk-metrics/conditional-value-at-risk.md)
- **Soglia VaR** — la linea tratteggiata su *Distribuzione dei rendimenti giornalieri*: la perdita giornaliera che solo il 5% peggiore dei giorni ha superato → [Value at Risk] → [Value at Risk](../../../financial-theory/technical-analysis/risk-metrics/value-at-risk/index.md)
- **I giorni migliori** — sullo stesso grafico, la coda destra in verde: il guadagno che solo il 5% migliore dei giorni ha superato, lo specchio della soglia VaR. La riga sotto il grafico dice da dove inizia
- **Il giorno peggiore** — sotto *Un brutto giorno*: il singolo giorno peggiore del periodo e quando è avvenuto → [Peggior realizzazione](../../../financial-theory/technical-analysis/risk-metrics/worst-realization.md)
- **I 30 giorni peggiori** — sotto *Trenta brutti giorni*: il periodo di 30 giorni peggiore che il portafoglio ha realmente attraversato, e quando è avvenuto. *Trenta brutti giorni* è di per sé una media del 5% peggiore, che nessun singolo periodo ha mai registrato
- **La caduta peggiore** — il calo più profondo da un massimo a un minimo successivo, quando è iniziata e finita e quanto è durata → [Drawdown massimo](../../../financial-theory/technical-analysis/risk-metrics/max-drawdown.md)
- **Drawdown a rischio** — quanto sotto il proprio picco si trovava il portafoglio, escludendo il 5% peggiore dei suoi giorni → [Drawdown a rischio](../../../financial-theory/technical-analysis/risk-metrics/drawdown-at-risk.md)
- **Media oltre la soglia** — quanto sotto il proprio picco si trovava, in media, in quei giorni peggiori → [Drawdown a rischio condizionale](../../../financial-theory/technical-analysis/risk-metrics/conditional-drawdown-at-risk.md)
- **Sotto il picco, oggi** — quanto sotto il proprio ultimo massimo si trova oggi il portafoglio → [Drawdown attuale](../../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md)
- **Indice di Ulcer** — sotto *La caduta peggiore*, accanto a Drawdown a rischio: quanto sono state profonde e lunghe le cadute; più basso è, più calmo è il portafoglio → [Indice di Ulcer](../../../financial-theory/technical-analysis/risk-metrics/ulcer-index.md)

**Come leggerlo**

- **Orizzonti diversi**: le schede passano da un giorno a un mese fino alla caduta peggiore, quindi non sommarle mai.
- **L'importo** accanto a ogni percentuale è quella perdita applicata al tuo patrimonio netto.
- **Passa il mouse su una barra** della distribuzione per vedere quanti giorni vi sono ricaduti e se si trova oltre la soglia o tra i giorni migliori. La rotellina o due dita ingrandiscono; con molte barre compare un dispositivo di scorrimento (slider) sotto il grafico.
- **Sotto il picco, oggi** compare solo finché il tuo portafoglio è sotto il suo ultimo massimo.
- **Le icone ? e ⓘ** accanto a un valore aprono la relativa pagina teorica.

---

*[⬅️ Torna alla scheda Rischio](index.md)*
