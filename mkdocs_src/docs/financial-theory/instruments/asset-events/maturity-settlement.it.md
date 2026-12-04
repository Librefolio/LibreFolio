# 🏁 Liquidazione a scadenza

Un evento di **liquidazione a scadenza** segna la fine di uno strumento finanziario a scadenza fissa — l'emittente restituisce il capitale (valore nominale) all'investitore e non vengono più effettuati calcoli di prezzo.

---

## 📖 Definizione

La scadenza è la data in cui uno strumento di debito (obbligazione, titolo di debito, certificato di deposito, prestito a termine) raggiunge la propria fine contrattuale. A questa data:

1. Il **capitale** (valore nominale / valore facciale) viene restituito all'investitore
2. Viene effettuato il **pagamento di interessi finale**, se applicabile
3. Lo strumento **cessa di esistere** — non avvengono più quotazioni né negoziazioni

### Strumenti con data di scadenza

| Strumento | Scadenza tipica | Liquidazione |
|------------|-----------------|------------|
| **Buoni del Tesoro** | 4 settimane – 1 anno | Valore nominale a scadenza |
| **Titoli di Stato** | 2 – 30 anni | Valore nominale + cedola finale |
| **Obbligazioni societarie** | 1 – 30 anni | Valore nominale + cedola finale |
| **Certificati di deposito** | 1 mese – 5 anni | Capitale + interessi maturati |
| **Depositi a termine** | 1 mese – 5 anni | Capitale + interessi |
| **Prestiti P2P** | 1 – 5 anni | Capitale residuo |

---

## 📉 Impatto sul prezzo di mercato

Man mano che un'obbligazione si avvicina alla scadenza, il suo prezzo di mercato converge verso il **valore nominale** (alla pari), indipendentemente dal fatto che sia stata negoziata sopra o sotto la pari:

$$
\lim_{d \to \text{maturity}} P(d) = \text{Face Value}
$$

Questo fenomeno è chiamato **pull to par**:

- **Obbligazioni sopra la pari** (prezzo > pari): il prezzo diminuisce gradualmente verso la pari
- **Obbligazioni sotto la pari** (prezzo < pari): il prezzo aumenta gradualmente verso la pari

!!! example "Esempio: scadenza di un titolo di Stato"

    Un titolo di Stato decennale con valore nominale di 1.000 € e cedola annuale del 3%:

    - **All'emissione** (2015): prezzo = 1.000 € (alla pari)
    - **A metà vita** (2020): prezzo = 1.050 € (sopra la pari, perché i tassi di mercato sono scesi)
    - **Vicino alla scadenza** (2024): prezzo = 1.005 € (convergenza verso la pari)
    - **Alla scadenza** (2025-01-15): l'investitore riceve:
        - 1.000 € (restituzione del valore nominale)
        - 30 € (cedola annuale finale)
        - Totale: 1.030 €

!!! example "Esempio: obbligazione zero-coupon"

    Un'obbligazione zero-coupon con valore nominale di 1.000 $ acquistata a 850 $:

    - **All'acquisto**: prezzo = 850 $ (sotto la pari)
    - **Alla scadenza**: l'investitore riceve 1.000 $
    - **Rendimento implicito**: 150 $ (1.000 $ − 850 $)
    - Nessun pagamento di interessi intermedi — l'intero rendimento deriva dalla liquidazione a scadenza

---

## 📊 Dopo la scadenza

Una volta registrato un evento di liquidazione a scadenza in LibreFolio:

- La **serie di prezzi** dell'asset termina alla data di scadenza
- L'importo della liquidazione rappresenta il **punto dati finale**
- L'asset può rimanere nel sistema per analisi storiche ma non riceverà nuovi dati di prezzo

!!! note "Eccezione: interessi tardivi dopo la scadenza"

    Gli asset prezzati dal provider **Investimento programmato** possono essere configurati con
    **Interessi tardivi**: dopo la fine dell'ultimo periodo pianificato, si applica prima un periodo
    di grazia configurabile (in giorni), poi un tasso di penalità continua a maturare oltre
    la scadenza. In tal caso la serie di prezzi non si interrompe alla scadenza. La
    serie termina solo se la configurazione degli interessi tardivi ha l'opzione **Genera interessi**
    attiva: il provider aggiunge quindi un `MATURITY_SETTLEMENT` sull'ultima data di
    maturazione tardiva e la serie si interrompe dopo di essa. Senza questa opzione, la maturazione non
    termina mai — vedi [provider Investimento programmato](../../../user/assets/providers/scheduled-investment.md#late-interest).

---

## 🧮 Come LibreFolio gestisce la liquidazione a scadenza

In LibreFolio, un evento `MATURITY_SETTLEMENT` viene registrato con:

- **Data**: la data di scadenza
- **Importo**: l'importo restituito in quel giorno (tipicamente il valore nominale / capitale; vedi la nota sul provider Investimento programmato qui sotto per come lo imposta il provider)
- **Valuta**: la valuta della liquidazione
- **Note**: descrizione facoltativa (ad es. "titolo di Stato decennale giunto a scadenza")

Per il provider **Investimento programmato** non esiste un'impostazione separata della data di scadenza: la data di scadenza è la `end_date` dell'**ultimo periodo di pianificazione**. Il provider crea automaticamente un `MATURITY_SETTLEMENT` a quella data solo se l'ultimo periodo ha l'opzione **Genera interessi** attiva e gli **interessi tardivi** sono disattivati. Il suo importo è ciò che resta dopo la cedola di quel giorno: il capitale quando la cedola finale viene pagata in quel giorno (la cedola è un evento `INTEREST` separato), oppure il valore maturato di quel giorno quando non viene pagata alcuna cedola. Con una liquidazione in essere, dopo la scadenza non si verifica alcuna ulteriore maturazione:

$$
\text{price}(d) = \begin{cases}
\text{initial\\_value} + \text{accrued}(d) - \Sigma\text{INT} + \Sigma\text{ADJ} & \text{if } d < \text{maturity} \\
\text{settlement\\_amount} & \text{if } d \geq \text{maturity}
\end{cases}
$$

Senza tale liquidazione (ultimo periodo con l'opzione **Genera interessi** disattivata, oppure interessi tardivi attivi senza la relativa opzione **Genera interessi**), la formula non si applica e non esiste alcun evento di liquidazione.

---

## 🔗 Correlati

- 📅 **[Panoramica degli eventi dell'asset](index.md)** — Tutti i tipi di evento
- 📈 **[Interesse](interest.md)** — Pagamenti periodici delle cedole prima della scadenza
- 📆 **[Convenzioni di conteggio dei giorni](../../fundamentals/day-count.md)** — Come viene calcolata la maturazione tra le date delle cedole
- 📊 **[Rettifica prezzo](price-adjustment.md)** — Variazioni di valore non monetarie prima della scadenza
