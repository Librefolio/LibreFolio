# 📉 Quanto ha perso ciascuno di questi? {: #how-much-did-each-hurt }

Questa sezione mette ogni asset sulla stessa scala di danno: le sue perdite peggiori nel periodo e quanto resta ancora sotto il suo picco.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-hurt-table" alt="La tabella Quanto ha perso ciascuno di questi?: una riga per asset con Giornata brutta, Mese brutto, Peggior calo e quanto è durato, Sotto il picco ora e Risalita al picco" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Giornata brutta** — la perdita media nel 5% peggiore delle giornate (CVaR al 95%) → [VaR condizionale](../../../financial-theory/technical-analysis/risk-metrics/conditional-value-at-risk.md)
- **Mese brutto** — lo stesso su periodi reali di un mese → [VaR condizionale](../../../financial-theory/technical-analysis/risk-metrics/conditional-value-at-risk.md)
- **Peggior calo** — la caduta più profonda da un picco; *durato N g* conta i giorni fino a quando l'asset è tornato lì, o fino alla fine del periodo → [Drawdown massimo](../../../financial-theory/technical-analysis/risk-metrics/max-drawdown.md)
- **Sotto il picco ora** — quanto dista dal suo livello più alto nel periodo → [Drawdown attuale](../../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md)
- **Risalita al picco** — il guadagno necessario per tornarci: essere sotto del 20% richiede un +25% → [Cosa serve per tornare su](../../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md#what-it-takes-to-get-back)

**Come leggerlo**

- **Ogni colonna è un orizzonte a sé**, da un giorno all'intero periodo: confronta gli asset lungo una colonna, non sommare mai le colonne.
- **Non è una classifica**: la tabella si apre nell'ordine della tua selezione. Clicca il titolo di una colonna per ordinarla, o passaci sopra il mouse (su un telefono, tieni premuto) per sapere cosa misura.
- **Su un periodo breve**, **Giornata brutta** e **Mese brutto** possono restare vuoti mentre le colonne del drawdown sono compilate: richiedono più storia.

---

*[⬅️ Torna alla scheda Correlazione](index.md)*
