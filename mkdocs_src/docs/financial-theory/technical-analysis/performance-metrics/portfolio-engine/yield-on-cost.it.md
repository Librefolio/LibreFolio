# 💸 Rendimento sul costo (YOC)

Il rendimento sul costo (YOC) misura il **reddito lordo registrato prodotto per unità corrente sulle ultime 365 date di calendario**, rispetto al prezzo medio di carico per unità della posizione aperta ([Prezzo medio di carico, o PMC](../weighted-average-cost.md)). Ogni importo di reddito conta con il proprio segno, quindi una correzione registrata riduce il reddito invece di aggiungersi ad esso.

LibreFolio lo calcola separatamente per ogni coppia $(a,b)$:

$$
(a,b) = (\text{asset},\ \text{broker})
$$

Lo stesso asset detenuto presso due broker ha quindi due valori YOC indipendenti.

!!! warning "Reddito lordo registrato — non un rendimento al netto delle imposte"

    YOC utilizza gli importi di cassa delle transazioni `DIVIDEND` e `INTEREST` collegate all'asset, ciascuna con il proprio segno, e il valore delle transazioni `REWARD` collegate all'asset (reddito in natura: `cost_basis_override` × quantità, in `cost_basis_currency`, convertito alla data del reward). Un `REWARD` senza valore o senza valuta rende la coppia non disponibile (`missing_fx`). Un nuovo importo negativo viene rifiutato, ma righe più vecchie possono ancora contenerne uno: tale correzione riduce il reddito, come accade nella Dashboard. Le transazioni `TAX` e `FEE` separate non vengono sottratte, quindi il risultato non deve essere letto come performance di reddito al netto delle imposte o netta.

---

## 🧭 Ambito e finestra a ritroso

Sia $T$ la data di fine del report selezionata. YOC utilizza sempre la finestra inclusiva:

$$
\boxed{[T-364,\ T]}
$$

Questa finestra contiene 365 date di calendario ed è **indipendente dalla data di inizio del report**. Spostare l'inizio di un report della dashboard non cambia YOC quando $T$ resta invariata.

Solo le voci collegate all'asset del registro personale delle transazioni sono ammissibili:

| Incluso | Escluso |
|---|---|
| Righe `Transaction` collegate all'asset di tipo `DIVIDEND` o `INTEREST`, qualunque sia il segno del relativo importo di cassa, e di tipo `REWARD`, conteggiate al valore delle unità ricevute | Transazioni `TAX`, `FEE` e `ADJUSTMENT` separate |
| L'importo di cassa con segno, la valuta, la data, l'asset e il broker pagatore | Reddito da `AssetEvent` del provider o manuale |
| Reddito assegnato esattamente alla coppia $(a,b)$ | Reddito senza un asset |

Lo schema delle transazioni accetta un importo di cassa `DIVIDEND` o `INTEREST` esattamente pari a zero, ma rifiuta un nuovo importo negativo. Una riga negativa salvata in precedenza resta comunque ammissibile e conta con il proprio segno. Un `ADJUSTMENT` può influire sulla quantità rigiocata, sul PMC o sugli input di split collegati, ma non entra mai nel numeratore del reddito YOC.

Il calcolo non prevede un elenco consentito di classi di asset. Si applica a ogni tipo di posizione long aperta rappresentata dal motore di portafoglio, inclusi criptoasset e asset manuali, purché gli input richiesti di registro, PMC, split e FX siano validi.

---

## 🧮 Definizione matematica

Per ogni transazione di reddito ammissibile $j$:

| Simbolo | Significato |
|---|---|
| $D_j$ | Data della transazione |
| $I_j$ | Importo di cassa lordo della transazione nella valuta $c_j$, con il proprio segno: $I_j<0$ per una correzione negativa più vecchia |
| $C^*$ | Valuta del report selezionata |
| $q_j$ | Quantità long ammissibile presso il broker pagatore a fine giornata $D_j-1$ |
| $s_j$ | Prodotto dei rapporti di split collegati con data da $D_j$ a $T$, estremi inclusi |
| $w_{a,b,T}$ | Prezzo medio di carico per unità (PMC) della coppia $(a,b)$ a $T$, mantenuto in $C^*$ ai tassi storici |

### 💱 Conversione del reddito

Ogni importo di reddito viene convertito nella valuta del report alla propria data di transazione:

$$
I_j^* =
I_j \cdot \mathrm{fx}(c_j,C^*,D_j)
$$

### 🧬 Normalizzazione alle unità correnti

Il reddito per unità viene prima allocato sulla quantità ammissibile del giorno precedente, poi normalizzato per ogni split collegato valido alla data del reddito o successivo:

$$
g_{a,b,T}
=
\sum_{\substack{j \in (a,b)\\T-364 \leq D_j \leq T}}
\frac{I_j^*}{q_j \cdot s_j}
$$

Per uno split 2 a 1, $s_j=2$: il reddito storico per vecchia unità viene diviso per due, così da essere confrontabile con le unità correnti. È incluso anche uno split collegato datato $D_j$.

### 📊 Denominatore del prezzo medio di carico

Il denominatore è il prezzo medio di carico per unità della posizione, **già espresso nella valuta del report**: quando è stato costruito il prezzo medio di carico, ogni acquisizione vi è entrata al tasso della propria data (vedi la sezione multi-valuta di [Prezzo medio di carico](../weighted-average-cost.md)):

$$
w_{a,b,T}^*
=
\frac{C^{*}_{a,b,T}}{Q_{a,b,T}}
$$

dove $Q_{a,b,T}$ è la quantità del pool a costo medio della coppia a $T$ e $C^{*}_{a,b,T}$ il suo costo storico in $C^*$: ogni acquisizione $i$ ha aggiunto $P_i \cdot \mathrm{fx}(\mathrm{ccy}(P_i), C^*, d_i)$ per l'importo $P_i$ pagato alla data $d_i$, e ogni riduzione ha rimosso la sua quota proporzionale.

Non viene applicata alcuna conversione alla data di fine del report $T$: il denominatore è ciò che è stato pagato e non si muove con il tasso di cambio odierno.

LibreFolio riporta quindi:

$$
\boxed{
\mathrm{YOC}_{a,b,T}
=
\frac{g_{a,b,T}}{w_{a,b,T}^*}
}
$$

Il valore API è una frazione e la tabella Posizioni lo visualizza come percentuale. Un valore disponibile può essere positivo o esattamente zero. Quando $g_{a,b,T}<0$ — le correzioni della finestra superano il suo reddito — LibreFolio non mostra alcun YOC (vedi le regole di disponibilità di seguito).

---

## 🔁 Regole su quantità, custodia, trasferimenti e split

La quantità ammissibile $q_j$ viene deliberatamente valutata a **fine giornata prima del pagamento**:

- conta solo la quantità `LONG`;
- un **acquisto nello stesso giorno è escluso**;
- una **vendita nello stesso giorno è inclusa**, perché quelle unità esistevano a fine giornata $D_j-1$;
- la custodia del broker è rispettata durante tutto il replay dei trasferimenti;
- un frammento in transito conta ancora per il broker di origine, mai per la destinazione prima dell'arrivo;
- le unità che arrivano da un broker che non puoi vedere — per esempio come comproprietario del broker ricevente — contano dal loro arrivo: l'altro broker non viene mai rigiocato e il loro costo è il costo di carico proprio del trasferimento in arrivo, parte del prezzo medio di carico (senza di esso, YOC non è disponibile).

Il reddito resta associato al broker che lo ha registrato. Spostare unità dal broker A al broker B **non** trasferisce automaticamente il reddito storico di A nel valore YOC di B. Il reddito successivo registrato presso B utilizza la quantità ammissibile del giorno precedente di B e il prezzo medio di carico di B.

Gli split collegati successivi e nello stesso giorno riscalano il reddito per unità precedente nelle unità esistenti a $T$. LibreFolio utilizza righe di split collegati esplicite; non deduce una rettifica a livello di asset da uno split registrato solo presso un altro broker. Se un replay connesso tra broker contiene uno split ma manca una riga di split corrispondente per il broker del reddito o della posizione corrente, la normalizzazione è ambigua e YOC fallisce in modo chiuso. Uno split collegato non valido, duplicato, non corrispondente o non positivo rende ugualmente non disponibile la coppia interessata invece di produrre un risultato approssimativo.

Le transazioni `ADJUSTMENT` restano solo input di replay: possono modificare quantità o PMC e possono portare uno split collegato, ma i loro importi non contano mai come reddito.

??? example "Operazioni nello stesso giorno e uno split successivo"

    Supponi che un dividendo di 20 € sia registrato il 30 giugno. Il broker pagatore deteneva 100 unità long ammissibili a fine giornata del 29 giugno. Un acquisto o una vendita il 30 giugno non cambia quel denominatore.

    Uno split collegato 2 a 1 avviene tra il 30 giugno e $T$, quindi:

    $$
    g = \frac{20}{100 \times 2} = 0.10\ \mathrm{EUR}
    $$

    Se il prezzo medio di carico (PMC) a $T$ è 4,00 € per unità corrente:

    $$
    \mathrm{YOC} =
    \frac{0.10\ \mathrm{EUR}}{4.00\ \mathrm{EUR}}
    = 2.50\%
    $$

---

## 🌍 Risoluzione FX e provenienza

YOC utilizza la politica FX storica corrente del portafoglio:

- il reddito richiede FX per $D_j$;
- il prezzo medio di carico (PMC) non richiede FX a $T$: ciascuna delle sue acquisizioni è stata convertita alla propria data quando è stato costruito il prezzo medio di carico;
- quando la data esatta è assente, viene utilizzato il tasso memorizzato più recente a quella data o precedente;
- non viene sostituito alcun tasso forward.

La provenienza conserva sia la **data richiesta** sia la **data effettiva del tasso** di ogni conversione del reddito, oltre alla coppia di valute e ai giorni riportati all'indietro. Il tooltip della tabella Posizioni può quindi mostrare, per esempio, che una conversione del reddito del 30 giugno ha utilizzato il tasso più recente del 28 giugno.

Se una qualsiasi conversione del reddito richiesta non può essere risolta, l'intera coppia non è disponibile. Se il costo di un'acquisizione non può essere convertito — oppure un trasferimento o una rettifica non ha un costo di carico — il prezzo medio di carico stesso non è disponibile, e così anche YOC. LibreFolio non omette silenziosamente la transazione interessata né riutilizza un valore non correlato.

---

## 🚦 Disponibilità e comportamento fail-closed

YOC distingue un'assenza valida di reddito da un calcolo di cui non ci si può fidare.

| Stato | Significato | Cella della tabella Posizioni |
|---|---|---|
| **Disponibile** | Esiste almeno una transazione di reddito ammissibile, ogni input richiesto è valido e il reddito con segno per unità $g_{a,b,T}$ è zero o più. Il risultato è positivo quando $g_{a,b,T}>0$; è esattamente zero quando $g_{a,b,T}=0$ — per esempio quando ogni riga ammissibile è registrata con importo zero, oppure una correzione compensa esattamente il reddito. La provenienza contrassegna quel caso di zero esatto con `net_zero=true`. Non si applica alcuna età minima della coppia. | Percentuale con due decimali: per esempio, `2.50%` o `0.00%`. |
| **Nessun reddito** | Non esiste alcuna riga di reddito ammissibile nella finestra e la coppia ha una cronologia completa di 365 date nel registro. Il valore API è zero, ma questo stato è distinto da uno zero disponibile. | `-` con tooltip esplicativo e nessuna icona di avviso. |
| **Non disponibile** | La coppia senza reddito è troppo giovane, un input richiesto del registro/calcolo non ha superato la validazione, oppure le correzioni lasciano il reddito per unità sotto zero. Il suo valore è `null` e il suo motivo identifica la causa. | `-` con un'icona info e un tooltip personalizzato con il motivo. |

Il campo esterno `yield_on_cost` è obbligatorio e non nullo per ogni posizione. Un risultato non disponibile è quindi rappresentato dallo stato `unavailable` dell'oggetto risultato e da un `value` nullo, non da un campo esterno mancante o nullo.

Sia $F_{a,b}$ la data della prima transazione in assoluto collegata all'asset per la coppia. Un risultato senza reddito diventa valido solo quando:

$$
(T-F_{a,b})+1 \geq 365
$$

Equivalentemente, $F_{a,b} \leq T-364$. Chiudere e successivamente riaprire la posizione **non** azzera questa età: la prima transazione originale della coppia resta il riferimento.

Questa soglia di un anno viene valutata **solo quando la finestra a ritroso non contiene transazioni di reddito ammissibili**. Non è una regola di annualizzazione: una coppia più giovane con reddito registrato valido può avere un valore YOC disponibile, perché la metrica somma semplicemente il reddito osservato all'interno di $[T-364,T]$.

Il calcolo fallisce in modo chiuso in presenza di una qualsiasi di queste condizioni:

- una transazione `DIVIDEND` o `INTEREST` non ha quantità long ammissibile a fine giornata $D_j-1$ (in tal caso un `REWARD`, come un airdrop o un reward di apprendimento, viene invece saltato: resta fuori dal numeratore e non rende la coppia non disponibile, mentre il suo valore continua a contare nel costo medio);
- il replay delle transazioni o dei trasferimenti è incoerente;
- i dati degli split collegati non sono validi o sono incoerenti;
- manca il FX storico richiesto;
- il prezzo medio di carico (PMC) è mancante o non positivo — per “mancante” si intende anche un’acquisizione il cui costo non può essere convertito o non ha un costo di carico.

Un solo input richiesto errato rende l'intera coppia non disponibile. Non esiste alcuna somma parziale, sostituto tramite evento dell'asset, fallback al reddito del provider o approssimazione tramite quantità corrente.

Un reddito negativo non è un input errato, ma non lascia alcun rendimento da mostrare. Quando ogni input è valido e $g_{a,b,T}<0$ — le correzioni registrate nella finestra superano il suo reddito — la coppia non è disponibile con motivo `negative_net_income`, e il tooltip della tabella Posizioni mostra *Le correzioni superano il reddito dell'ultimo anno.* La sua provenienza conserva il reddito negativo per unità (`gross_income_per_unit`). Una somma esattamente pari a zero non rientra in questo caso: resta disponibile a `0.00%`, con `net_zero=true`.

---

## 🖥️ Leggere YOC in LibreFolio

YOC compare nella tabella **Posizioni** condivisa, usata sia dalla scheda Posizioni della Dashboard sia dalla scheda Posizioni di ciascun broker:

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-yoc" alt="Posizioni — Rendimento sul costo">
</div>

- visibile per impostazione predefinita subito accanto a **Annualizzato**;
- i valori disponibili, incluso lo zero esatto, sono fissati a due decimali;
- i valori positivi non hanno un `+` iniziale;
- uno zero disponibile appare come `0.00%` e ha `net_zero=true` nella sua provenienza;
- un trattino normale per assenza di reddito non ha icona di avviso;
- un trattino non disponibile ha un'icona info il cui tooltip spiega il motivo specifico e la provenienza disponibile;
- le scelte mostra/nascondi sono condivise tra le viste Dashboard e broker e persistono tra le sessioni.

Ogni riga resta specifica del broker. Nell'ambito multi-broker della Dashboard, due righe per lo stesso asset possono quindi mostrare valori diversi. Vedi [Posizioni e analisi](../../../../user/dashboard/positions/index.md) per la guida alla tabella destinata all'utente.

---

## ⚖️ Che cosa non è YOC

| Metrica | Denominatore e orizzonte | Perché differisce dal valore YOC di LibreFolio |
|---|---|---|
| [**Rendimento da dividendo di mercato**](../../../instruments/asset-events/dividend.md) | Dividendo annuo per azione diviso per il prezzo di mercato corrente | Misura di mercato/provider; YOC utilizza solo il reddito personale registrato e il prezzo medio di carico (PMC). |
| **Rendimento di cassa cumulativo** | Reddito totale dell'intera vita diviso per il costo di carico totale corrente | YOC utilizza solo $[T-364,T]$, ricostruisce il reddito per unità storica ammissibile e non divide la liquidità dell'intera vita per il costo di carico aggregato odierno. |
| [**Rendimento netto annualizzato / CAGR**](net-annualized-return.md) | Rendimento totale netto composto sulla finestra di detenzione | Include performance di mercato, reddito, commissioni e imposte; YOC isola il reddito lordo registrato e non viene annualizzato a partire da un rendimento cumulativo. |
| [**Rendimento corrente dell'obbligazione**](../../../instruments/asset-events/interest.md) | Cedola annua divisa per il prezzo corrente dell'obbligazione | Misura cedola/prezzo a livello di strumento; YOC utilizza il registro broker registrato dall'investitore e il PMC. |
| [**Rendimento alla scadenza (YTM)**](../../../instruments/asset-events/interest.md) | Tasso di sconto che equipara le cedole future e il valore di rimborso di un'obbligazione al prezzo | IRR obbligazionario prospettico; YOC è a ritroso, basato sulle transazioni e si applica a ogni tipo di posizione. |

---

## 🔗 Correlati

- 📊 [Prezzo medio di carico](../weighted-average-cost.md) — denominatore del prezzo medio di carico
- 🖥️ [Posizioni della Dashboard](../../../../user/dashboard/positions/index.md) — stati delle colonne, formattazione e preferenza condivisa
- 💰 [Transazioni di dividendi e interessi](../../../instruments/transaction-types/dividend-interest.md) — voci ammissibili del registro personale
- ⚙️ [Motore di portafoglio](index.md) — stato della posizione e livello delle metriche
