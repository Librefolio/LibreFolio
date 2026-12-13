# <img src="../../../../../static/scheduled_investment.png" alt=""> Investimento programmato

Il provider Investimento programmato calcola il valore di un asset dal suo piano interessi invece di leggere un prezzo di mercato. Usalo per conti di risparmio, depositi vincolati, prestiti P2P o di crowdfunding e obbligazioni che segui tramite gli interessi maturati. Nell'elenco **Provider** è chiamato **Calcolatore investimento programmato**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="provider-scheduled-investment" alt="La sezione Provider della finestra dell'asset con il Calcolatore investimento programmato e il piano degli interessi di un'obbligazione"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## 🔍 Cosa offre

- ✅ **Prezzo attuale** e **storico**, calcolati dal tuo piano interessi: non viene interrogato alcun sito web e lo stesso piano interessi restituisce sempre gli stessi valori.
- ✅ **Eventi**: con **Genera Cedola**, i pagamenti di interessi e un regolamento finale a scadenza, più gli eventi che aggiungi tu.
- ❌ **Ricerca** e **dettagli**: non applicabili. Non c'è nemmeno un identificativo da digitare: LibreFolio ne crea uno per te.

## 📋 Editor del piano interessi {: #interest-schedule-editor }

Scegliendo il provider in **Assegnazione provider** si apre l'editor **Piano interessi**. Inizia con le impostazioni valide per l'intero piano interessi:

- **Valore iniziale** e **Valuta**: l'importo investito, o il valore nominale — ad es. 10.000 EUR.
- **Tipo di interesse**: **Semplice** o **Composto** — vedi
  [Come viene calcolato il valore](#how-value-is-calculated).
- **Conteggio dei giorni**: come vengono contati i giorni di un anno — **ACT/365**, **ACT/360**, **ACT/ACT** o
  **30/360**. Vedi [Convenzioni di conteggio dei giorni](../../../financial-theory/fundamentals/day-count.md).

Poi aggiungi i periodi con **Aggiungi primo periodo**, e **Aggiungi periodo** per i successivi:

| Colonna | Cosa inserire |
|---|---|
| **Periodo** | Data di inizio e data di fine, entrambe incluse |
| **Tasso %** | Il tasso annuo in percentuale: `5.00` significa 5% all'anno |
| **Frequenza** | Ogni quanto matura l'interesse: Giornaliera, Settimanale, Mensile, Trimestrale, Semestrale o Annuale |
| **Genera Cedola** | Spuntala per pagare gli interessi maturati a ogni data di scadenza |

I periodi devono susseguirsi, senza lacune né sovrapposizioni. **Dividi** taglia un periodo in due; spunta periodi adiacenti e clicca **Unisci** nella barra del titolo della sezione per unirli. **Unisci** mostra quanti periodi unisce; compare a partire da due periodi e resta disattivato, spiegandone il motivo, quando i periodi spuntati non sono adiacenti. **Elimina** nella stessa barra rimuove i periodi spuntati.

!!! note "Limiti del piano interessi"

    Ogni periodo deve essere compreso tra il 1° gennaio 1900 e il 31 dicembre 2200, e l'intero piano interessi può
    coprire al massimo 100 anni, con un massimo di 1.200 periodi. Anche i giorni di grazia degli
    [interessi di mora](#late-interest) sono al massimo 100 anni (36.525 giorni). Un piano interessi che esce da
    questi limiti viene rifiutato: **Test configurazione** e il calcolo del prezzo (**Ricalcola** nella
    pagina dell'asset) segnalano parametri non validi.

### ⚡ Interessi di mora {: #late-interest }

Per un prestito rimborsato in ritardo, attiva **⚡ Interessi di mora** sotto i periodi: l'asset continua a crescere
dopo la fine dell'ultimo periodo. Compare una riga di mora con il proprio **Tasso %**, **Frequenza** e
**Genera Cedola**. Clicca sul relativo periodo per impostare i giorni di grazia e scegli **Semplice** o
**Composto** (predefinito) accanto all'interruttore.

- Durante i giorni di grazia, l'interesse continua a maturare al tasso dell'ultimo periodo.
- Terminati i giorni di grazia, si applica il tasso di mora.
- Con **Genera Cedola** della riga di mora, gli interessi di mora vengono pagati come evento **Interesse** a
  ciascuna delle sue date di **Frequenza**.

### 📅 Eventi dell'asset

Aggiungi eventi una tantum con **Aggiungi evento**: una **Data**, un **Tipo**, un **Valore** e **Note** facoltative.
Ogni evento ha effetto dalla propria data in avanti.

| Tipo | Effetto sul valore |
|---|---|
| **Interesse** | Un pagamento di interessi che hai ricevuto: il valore scende di quell'importo |
| **Rettifica prezzo** | Una svalutazione (negativa) o una rivalutazione (positiva) |
| **Regolamento a scadenza** | Solo una registrazione: un evento che aggiungi tu viene elencato ma non modifica il valore. Il regolamento reale, che chiude l'asset e ne arresta la variazione di valore, è generato da LibreFolio quando **Genera Cedola** è spuntato sull'ultimo periodo e gli interessi di mora sono disattivati |

## 🧮 Come viene calcolato il valore {: #how-value-is-calculated }

LibreFolio percorre il piano interessi giorno per giorno. Al giorno $d$ il valore è

$$
V(d) = V_0 + I(d) - \sum \text{Eventi di interesse} + \sum \text{Rettifiche prezzo}
$$

dove $V_0$ è il **Valore iniziale**, $I(d)$ l'interesse maturato fino a quel momento, e le somme coprono gli
eventi fino al giorno $d$. Ogni giorno aggiunge interesse al tasso annuo del periodo $r$ per $\Delta t$, la
quota giornaliera dell'anno secondo il **Conteggio dei giorni** (ad esempio $1/365$ con ACT/365):

- **Semplice** — interesse solo sul valore iniziale: $\Delta I = V_0 \, r \, \Delta t$
- **Composto** — interesse anche sugli interessi già maturati: $\Delta I = (V_0 + I) \, r \, \Delta t$

Con **Genera Cedola**, a ogni data di scadenza il guadagno $V(d) - V_0$, quando positivo, viene pagato
come evento di interesse: il valore riparte da $V_0$, e $I$ e le somme ripartono da zero.

- **Prima del primo periodo**, il valore è il valore iniziale.
- **Dopo l'ultimo periodo**, resta al suo importo finale, a meno che gli interessi di mora siano attivi. Con
  **Genera Cedola** sull'ultimo periodo e senza interessi di mora, l'ultima cedola viene pagata alla data
  di fine e un evento di regolamento a scadenza chiude l'asset al valore rimasto dopo di essa: il valore iniziale.
- **Il grafico** riceve un punto a ogni data di **Frequenza**: scegli **Giornaliera** per una linea fluida.

??? example "🧮 Un prestito di 10.000 € al 5%, con una cedola ogni mese"

    Interesse semplice, ACT/365, un periodo che inizia il 1° gennaio, **Frequenza** Mensile,
    **Genera Cedola** spuntato. La prima data di scadenza è il 1° febbraio, 31 giorni dopo: il prestito ha
    maturato circa 42,47 € ($10\,000 \times 0.05 \times 31/365$). Tale importo viene pagato come
    evento di interesse, e il valore torna a 10.000 € per crescere di nuovo a febbraio.

## 🔗 Correlati

- 📅 **[Eventi dell'asset](../detail/events.md)** — Come gli eventi compaiono sul grafico dell'asset
- 🛠️ **Per gli sviluppatori: [Provider Investimento programmato](../../../developer/backend/assets/provider_scheduled_investment.md)** — Motore, eventi e cache
