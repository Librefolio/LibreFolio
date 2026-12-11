# 🧩 Altri effetti del periodo

Due parti della componente Altro del periodo ([P&L periodo](index.md#decomposition)) appartengono a un broker, non a una posizione. La vista Periodo della tabella Posizioni le mostra in righe proprie, tra gli altri effetti del periodo, una per broker.

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-fx-on-cash" alt="Posizioni — effetto cambio sulla liquidità">
</div>

## 💵 Effetto cambio sulla liquidità {: #fx-on-cash }

Per ciascun broker $b$ che detiene liquidità in una valuta diversa da $C^*$, nel periodo $(t_0, t_1]$, con $t_0$ stato di apertura:

$$
\mathrm{FXonCash}_b = \sum_{c \neq C^*} \Bigl[N_{b,c}(t_1)\,\mathrm{fx}(c, C^*, t_1) - N_{b,c}(t_0)\,\mathrm{fx}(c, C^*, t_0)\Bigr] - \sum_{\substack{m \in (t_0, t_1] \\ \mathrm{ccy}(m) \neq C^*}} s_m \cdot \mathrm{amount}_m \cdot \mathrm{fx}(\mathrm{ccy}(m), C^*, d_m)
$$

$N_{b,c}(t)$ è il saldo che $b$ detiene nella valuta $c$ al giorno $t$, scalato per la quota del broker, e $\mathrm{fx}$ il tasso più recente alla data o a una data precedente. La seconda somma copre i movimenti di $b$ in valuta estera datati nel periodo: ciascun importo, scalato per la quota $s_m$, al tasso della propria data $d_m$.

Il primo termine è la variazione di valore della liquidità estera, il secondo ciò che i movimenti hanno apportato o prelevato: la differenza è ciò che i tassi di cambio hanno fatto alla liquidità detenuta dal broker. È pari ai risultati di cambio che il motore registra nei giorni di variazione del tasso del periodo ([§6](../cash-pools.md#exchange-result-on-foreign-cash)). La liquidità in $C^*$ non ne ha.

??? example "Esempio: dollari presso un broker su una dashboard in euro"

    Un broker detiene 1.000 USD per l'intero periodo mentre il tasso passa da 0,90 a 0,92 EUR per USD:

    $$
    \mathrm{FXonCash} = 1{,}000 \times 0.92 - 1{,}000 \times 0.90 = +20 \text{ EUR}
    $$

    Con un deposito di 500 USD a metà periodo a 0,91, e 0,92 alla fine:

    $$
    \mathrm{FXonCash} = 1{,}500 \times 0.92 - 1{,}000 \times 0.90 - 500 \times 0.91 = 1{,}380 - 900 - 455 = +25 \text{ EUR}
    $$

    Il deposito è entrato nel capitale a €455; i +€25 sono ciò che i dollari hanno guadagnato contro l'euro mentre il broker li deteneva.

## 🔀 Trasferimenti a valore di mercato {: #transfers-at-market-value }

In una vista che seleziona solo alcuni broker, una gamba di trasferimento il cui lato opposto è fuori dalla vista è capitale in natura al suo valore di mercato alla sua data, mentre il costo della posizione si sposta con essa ([Capitale versato](../deposited-capital/index.md)). Ciò comprende i titoli inviati a un broker non selezionato, ricevuti da uno, o un trasferimento senza controparte.

Il guadagno maturato dalle unità presso l'altro broker non è quindi né in $\Delta\mathrm{UGL}$ né nel P&L realizzato: è la seconda parte della componente Altro. Per ciascun broker $b$ della vista, sulle gambe $\ell$ datate in $(t_0, t_1]$:

$$
\mathrm{TMV}_b = \sum_{\ell \in (t_0, t_1]} \bigl(\mathrm{Cost}_\ell - \mathrm{Capital}_\ell\bigr)
$$

$\mathrm{Capital}_\ell$ è il valore di mercato che la gamba aggiunge al capitale (positivo quando ricevuto, negativo quando inviato) e $\mathrm{Cost}_\ell$ il costo che sposta nella posizione (stesso segno), entrambi in $C^*$ alla quota del broker. Per unità con valore di mercato $\mathrm{MV}$ e costo $C$:

| Gamba | $\mathrm{Capital}$ | $\mathrm{Cost}$ | Contributo |
|-----|---------|------|--------------|
| Inviata fuori dalla vista | $-\mathrm{MV}$ | $-C$ | $+(\mathrm{MV} - C)$ |
| Ricevuta da fuori dalla vista | $+\mathrm{MV}$ | $+C$ | $-(\mathrm{MV} - C)$ |

La vista del mittente considera come proprio risultato il guadagno che le unità hanno prodotto mentre le deteneva. La vista del destinatario parte dal valore con cui arrivano, quindi ciò che hanno guadagnato prima non è un suo risultato e viene tolto.

Una cifra sotto la soglia di arrotondamento non è mostrata, e il residuo diminuisce dell'importo mostrato. Con entrambi i broker selezionati nulla cambia: la coppia è interna, e le unità si limitano a dividere il risultato tra le due righe ([Contributo per posizione](per-position.md)).

??? example "Esempio: unità acquistate presso un broker e inviate a un altro"

    10 unità acquistate a 50 ciascuna (costo €500) sul broker A vengono inviate al broker B quando valgono €800.

    - **Vista solo su A:** le unità escono a €800 di capitale e portano con sé €500 di costo: $\mathrm{TMV}_A = -500 + 800 = +300$ EUR.
    - **Vista solo su B:** le unità arrivano a €800 di capitale con €500 di costo: $\mathrm{TMV}_B = 500 - 800 = -300$ EUR.
    - **Vista su A e B:** nessuna riga di questo tipo.

