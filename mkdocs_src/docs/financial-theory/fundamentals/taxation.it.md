# 💰 Tassazione ed efficienza fiscale

Comprendere la tassazione è essenziale per massimizzare i rendimenti degli investimenti nel lungo periodo. Questa pagina illustra i fondamenti teorici — **non le regole specifiche di una giurisdizione** — dell'interazione tra imposte e crescita del portafoglio.

!!! warning "Non è consulenza finanziaria"

    LibreFolio non fornisce consulenza fiscale. Ogni giurisdizione ha regole diverse in materia di aliquote fiscali, periodi di detenzione, riporto delle minusvalenze e metodi di abbinamento. Consulta un professionista fiscale qualificato per la tua situazione specifica.

---

## 📊 Plusvalenze e minusvalenze

Quando vendi un asset, la differenza tra il prezzo di vendita e il prezzo di acquisto determina la tua **plusvalenza** o **minusvalenza**:

$$
\text{Plusvalenza} = P_{sell} - P_{buy} - \text{Commissioni}
$$

- **Plusvalenza** ($> 0$): hai venduto a un prezzo superiore a quello pagato → evento imponibile nella maggior parte delle giurisdizioni
- **Minusvalenza** ($< 0$): hai venduto a un prezzo inferiore a quello pagato → può compensare plusvalenze future

### 🔄 Realizzate vs non realizzate

| Tipo | Definizione | Impatto fiscale |
|------|-----------|------------|
| **Non realizzate** (plusvalenza/minusvalenza sulla carta) | Asset ancora detenuto; la plusvalenza/minusvalenza esiste solo sulla carta | Non tassata (nella maggior parte delle giurisdizioni) |
| **Realizzate** | Asset venduto; la plusvalenza/minusvalenza è definitivamente realizzata | In genere fa scattare un evento fiscale |

Questa distinzione è alla base del **differimento fiscale**: non vendendo, rimandi l'evento fiscale a tempo indeterminato.

### 📋 Metodi di abbinamento

Quando hai acquistato lo stesso asset più volte a prezzi diversi, a quale acquisto viene abbinata una vendita?

| Metodo | Regola | Effetto |
|--------|------|--------|
| **FIFO** (First In, First Out) | Le quote più vecchie vengono vendute per prime | Default più comune |
| **LIFO** (Last In, First Out) | Le quote più recenti vengono vendute per prime | Può minimizzare/massimizzare le plusvalenze |
| **Prezzo medio di carico (PMC)** | Nessun lotto viene abbinato: ogni unità porta il prezzo medio di carico del pool | Uniforma il risultato sugli acquisti |
| **Identificazione specifica** | Scegli tu quale lotto vendere | Massima ottimizzazione fiscale |

Un piccolo esempio. Acquistate 10 unità a 100 a gennaio e 10 a 120 a marzo; 10 vendute a 130 a giugno:

| Metodo | Lotto chiuso | Realizzato | Cosa resta |
|--------|-----------|----------|------------|
| FIFO | Gennaio | $10 \times (130 - 100) = 300$ | 10 a 120 |
| LIFO | Marzo | $10 \times (130 - 120) = 100$ | 10 a 100 |
| Prezzo medio di carico (110) | nessuno | $10 \times (130 - 110) = 200$ | 10 a 110 |

Nel corso dell'intera vita di una posizione i metodi realizzano lo stesso totale; differiscono in **quando** la plusvalenza viene realizzata, e quindi in quale anno fiscale ricade.

!!! info "LibreFolio abbina in FIFO e in LIFO"

    L'analisi dei lotti calcola entrambi gli abbinamenti a runtime, in un'unica richiesta, e il pannello dei lotti passa dall'uno all'altro (prima FIFO, scelta non salvata). L'abbinamento viene calcolato su richiesta e non viene mai memorizzato nel database. Il resto dell'app — la Dashboard, le pagine dei broker — calcola il realizzato sul **prezzo medio di carico (PMC)**, che non è un metodo di abbinamento: le righe del [prezzo medio di carico (PMC)](../technical-analysis/performance-metrics/weighted-average-cost.md) sono affiancate ai lotti. L'identificazione specifica (scelta del lotto) non è offerta.

### 🇮🇹 Italia: quale metodo indica la legge { #italy }

La legge italiana prevede un metodo diverso per ciascuno dei due regimi fiscali previsti per le persone fisiche:

| Regime | Chi calcola l'imposta | Metodo | Fonte |
|--------|----------------------|--------|-------|
| **Dichiarativo** (autodichiarato) | Tu, nella tua dichiarazione dei redditi | **LIFO**: le unità vendute per prime sono quelle acquisite più di recente | Art. 67, comma 1-bis, TUIR (d.P.R. 917/1986), per i redditi del 2026; dal 1° gennaio 2027 art. 76, comma 2, del nuovo TUIR (d.lgs. 19 giugno 2026, n. 117), invariato nella sostanza. L'Agenzia delle Entrate lo chiama «metodo L.I.F.O.» (Risposta n. 204/2023) |
| **Amministrato** (gestito dal broker) | L'intermediario, in qualità di sostituto d'imposta | **Prezzo medio di carico (PMC)** di ciascuna categoria omogenea: nessun lotto viene abbinato | Art. 6, comma 4, d.lgs. 461/1997; dal 2027 art. 306, comma 5, del nuovo TUIR |

Il FIFO non è il metodo di nessuno dei due regimi. Quindi, per chi presenta la dichiarazione in Italia, la **vista LIFO** del pannello dei lotti è quella vicina alla legge; per chi rientra nel regime amministrato, il dato più vicino è la plusvalenza realizzata sul prezzo medio di carico (PMC) mostrata dalla Dashboard e dalle pagine dei broker.

!!! warning "Tre limiti dell'abbinamento di LibreFolio"

    1. **Un lotto viene datato con i dati di cui dispone LibreFolio.** Quando tutti i broker di un trasferimento sono inclusi nell'analisi, un lotto trasferito conserva la data di acquisto e la coda del broker di arrivo lo ordina in base a tale data. Viste da un solo broker, le unità arrivano senza data di acquisto, quindi il lotto nasce il giorno in cui arriva. La Dashboard e la pagina di un broker possono quindi datare un lotto in modo diverso e chiuderne un altro, in entrambi i metodi.
    2. **La coda è per broker.** Una vendita chiude i lotti detenuti presso il broker che vende, sia in FIFO sia in LIFO. La regola sul LIFO non specifica il conto: le fonti non concordano se si applichi per conto (l'Agenzia, sui conti in valuta estera: «per ciascun conto», Risposta n. 204/2023) o a tutti i conti del contribuente (un commento su Il Sole 24 Ore, 8 dicembre 2018).
    3. **Il regime amministrato non abbina i lotti.** Lì la legge usa il prezzo medio di carico (PMC): leggi la plusvalenza realizzata sul prezzo medio di carico (PMC), non una vista per lotti.

!!! info "Punti che le fonti lasciano aperti"

    - **ETF e fondi**: una plusvalenza è reddito di capitale, una minusvalenza è «reddito diverso»; la regola della ritenuta parla del prezzo medio di carico (PMC) di sottoscrizione o acquisto, mentre la minusvalenza segue l'art. 67. Nel regime autodichiarato le guide non concordano, e nessun documento dell'Agenzia lo chiarisce.
    - **Cripto-attività**: il comma 1-bis non le nomina; il LIFO per esse nel regime autodichiarato è prassi riportata da fonti secondarie, non il testo della legge.

    Fonti: [Agenzia delle Entrate, Risposta n. 204/2023](https://www.agenziaentrate.gov.it/portale/documents/20143/4988698/Risposta+n.+204_2023.pdf/5189c15d-4fe7-f043-606b-2843bc00df74);
    [art. 67 TUIR](https://www.brocardi.it/testo-unico-imposte-redditi/titolo-i/capo-vii/art67.html);
    [d.lgs. 117/2026, nuovo TUIR (Gazzetta Ufficiale)](https://www.gazzettaufficiale.it/eli/id/2026/07/03/26G00131/sg);
    [art. 6 d.lgs. 461/1997 (Normattiva)](https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:1997-11-21;461~art6).

---

## 🔄 Riporto delle minusvalenze

La maggior parte delle giurisdizioni consente di **riportare** le minusvalenze per compensare plusvalenze future:

$$
\text{Plusvalenza imponibile}_t = \max(0, \text{Plusvalenze realizzate}_t - \text{Minusvalenze riportate}_{t-1})
$$

Parametri chiave che variano da giurisdizione a giurisdizione:

- ⏳ **Durata**: per quanto tempo le minusvalenze possono essere riportate (ad es. 4 anni in Italia, illimitate in Germania, 7 anni negli Stati Uniti per alcune tipologie)
- 📊 **Ambito**: se le minusvalenze di una classe di asset possono compensare le plusvalenze di un'altra
- 🚫 **Regole sulle wash sale**: restrizioni sul riacquisto di un asset venduto entro un breve intervallo di tempo per poter dedurre la minusvalenza

---

## ⏳ Vantaggio del differimento fiscale { #tax-deferral-advantage }

Uno dei concetti più potenti nell'investimento fiscalmente efficiente è **rimandare** il più possibile l'evento fiscale. La matematica favorisce nettamente il differimento:

### 📐 La formula

Confronta due scenari su $n$ anni con rendimento annuo $r$ e aliquota fiscale $\tau$:

**Scenario A — Tassazione annuale** (ad es. fondo a distribuzione):

$$
V_A = P \cdot (1 + r \cdot (1 - \tau))^n
$$

**Scenario B — Tassazione alla fine** (ad es. fondo ad accumulazione):

$$
V_B = P \cdot (1 + r)^n - \tau \cdot [P \cdot (1 + r)^n - P] = P \cdot [(1 + r)^n \cdot (1 - \tau) + \tau]
$$

### 📊 Esempio numerico

Con $P = 10{,}000$, $r = 7\%$, $\tau = 26\%$, $n = 20$ anni:

| Scenario | Valore finale | Rendimento effettivo |
|----------|------------|-----------------|
| Tassazione annuale | 27.458 € | 5,18% p.a. |
| Tassazione alla fine | 31.236 € | 5,86% p.a. |
| **Vantaggio del differimento** | **+3.778 €** | **+0,68% p.a.** |

```mermaid
xychart-beta
    title "10.000 € al 7 %, imposta 26 %"
    x-axis "Anni" [0, 5, 10, 15, 20, 25, 30]
    y-axis "Valore finale (€)" 10000 --> 60000
    line [10000, 12873, 16570, 21330, 27458, 35345, 45498]
    line [10000, 12979, 17157, 23017, 31236, 42763, 58931]
```

La linea superiore è l'imposta pagata alla fine, quella inferiore l'imposta pagata ogni anno. Il divario è piccolo per un decennio, poi cresce più in fretta di entrambe le linee: su 30 anni supera i 13.000 € sullo stesso investimento di 10.000 €.

---

## 📦 Strumenti ad accumulazione vs a distribuzione

Questo vantaggio del differimento si manifesta direttamente nella scelta tra strumenti di investimento ad accumulazione e a distribuzione:

### 📈 Ad accumulazione (ad es. ETF Acc)

- I dividendi sono **reinvestiti internamente** dal fondo
- **Nessun evento imponibile** finché non vendi le quote del fondo
- Pieno beneficio della [crescita composta](../technical-analysis/synthetic-benchmarks/compound.md) sull'importo al lordo delle imposte
- Ideale per investitori di lungo periodo che cercano la massima crescita

### 💵 A distribuzione (ad es. ETF Dist)

- I dividendi ti vengono **corrisposti periodicamente**
- Ogni distribuzione è un **evento imponibile** (tassata immediatamente)
- Ricevi liquidità ma perdi il beneficio della capitalizzazione sulla parte tassata
- Utile se hai bisogno di reddito dai tuoi investimenti

### 🔗 Collegamento ai modelli di crescita

- La **[crescita lineare](../technical-analysis/synthetic-benchmarks/linear.md)** approssima il comportamento quando i dividendi vengono incassati ma **non reinvestiti** — la crescita è additiva
- La **[crescita composta](../technical-analysis/synthetic-benchmarks/compound.md)** rappresenta il caso ideale con pieno reinvestimento — la crescita è moltiplicativa e trae il massimo beneficio dal differimento fiscale

---

## ⚠️ Considerazioni specifiche per giurisdizione

Ogni paese ha il proprio quadro fiscale. Parametri chiave che variano:

| Parametro | Esempi |
|-----------|---------|
| **Aliquota fiscale sulle plusvalenze** | 26% (Italia), 25% (Germania), 0-20% (Stati Uniti, a seconda del periodo di detenzione) |
| **Vantaggi del periodo di detenzione** | Alcuni paesi riducono le aliquote per le detenzioni di lungo periodo |
| **Durata del riporto delle minusvalenze** | 4 anni (Italia), illimitate (Germania), 7 anni (Stati Uniti per alcune tipologie) |
| **Trattati contro la doppia imposizione** | Influiscono sui dividendi di azioni estere |
| **Soglie esenti da imposta** | Soglie annuali al di sotto delle quali le plusvalenze non sono tassate |
| **Regole specifiche per le cripto-attività** | In rapida evoluzione; spesso trattate diversamente dagli asset tradizionali |

!!! abstract "Il ruolo di LibreFolio"

    LibreFolio registra le tue transazioni e calcola le plusvalenze/minusvalenze realizzate sul prezzo medio di carico (PMC) e per lotto in FIFO e in LIFO. Fornisce la **base dati** per la reportistica fiscale, ma non genera dichiarazioni fiscali né applica regole specifiche per giurisdizione. Esporta i dati delle tue transazioni e consulta un professionista fiscale.

---

## 🔗 Correlati

- 📈 **[Rendimenti e tassi di crescita](returns.md)** — Come misurare e annualizzare i rendimenti
- 🎯 **[Benchmark sintetici](../technical-analysis/synthetic-benchmarks/index.md)** — Visualizzazione della crescita lineare vs composta
- 📅 **[Convenzioni di conteggio dei giorni](day-count.md)** — Come i periodi temporali influenzano i calcoli
