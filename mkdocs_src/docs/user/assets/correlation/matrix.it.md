# 🕸️ Correlazione {: #correlation }

Questa sezione risponde a *quali di questi si muovono insieme?* — per individuare gli asset che sono in realtà la stessa scommessa e quelli che fanno da cuscinetto agli altri.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-correlation" alt="La sezione Correlazione con cinque asset: la matrice triangolare con la sua legenda, i cinque pulsanti di ordinamento e i badge di tipo, settore e regione; La lista Le più simili accosta RE Loan Roma a RE Loan Milano a 0,94, quasi identici, e la lista Quelle che compensano è vuota" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Coefficiente di correlazione (ρ)** — quanto strettamente due asset si sono mossi insieme, da −1 (sempre opposti) a +1 (sempre insieme) → [Correlazione](../../../financial-theory/technical-analysis/risk-metrics/correlation.md#interpretation)
- **Ordina per similarità** — l'ordine predefinito: gli asset strettamente legati stanno fianco a fianco, così i gruppi ridondanti emergono come blocchi → [Correlazione](../../../financial-theory/technical-analysis/risk-metrics/correlation.md#why-the-matrix-answers-am-i-diversified)

**Come leggerlo**

- **Un quadrato per ogni coppia**: blu quando i due asset si muovono insieme, rosso quando si muovono in direzioni opposte, grigio quando si muovono in modo indipendente. Passa il mouse o toccalo per il valore a parole.
- **Parti dalle due liste**: **Le più simili** indica le coppie che sono quasi la stessa esposizione; la lista **Quelle che compensano** indica le coppie che si fanno da cuscinetto. Una lista vuota è già un risultato. Clicca una coppia per trovarla nella matrice.
- **Un trattino non è uno zero**: non è stato possibile misurare la coppia — storia troppo breve, o un prezzo che non si è mai mosso.
- **I pulsanti di ordinamento** riordinano la matrice; non cambiano mai un valore. Ci sono sempre tutti e cinque — per similarità, tipo, settore, regione e nome; quello per cui la selezione non ha dati è in grigio, e toccandolo dice perché: nessun tipo, settore o regione noto per questi asset, oppure i loro dettagli ancora in caricamento o non caricati — ricarica la pagina per riprovare.
- **Sopra la matrice**, una riga di badge per tipo, settore e regione indica cosa contiene la selezione, indicando per ogni gruppo quanti asset copre.

---

*[⬅️ Torna alla scheda Correlazione](index.md)*
