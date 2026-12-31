# 📈 Rendimento annualizzato netto

## 💡 Scopo

LibreFolio riporta il rendimento annualizzato solo quando la finestra osservata è abbastanza lunga da rendere significativo l'interesse composto. La conversione condivisa è:

$$
\boxed{r_{\mathrm{ann}} = (1+r_{\mathrm{cum}})^{365/d}-1}
$$

dove $d$ è il numero di giorni di calendario. È l'inverso di:

$$
r_{\mathrm{cum}}=(1+r_{\mathrm{ann}})^{d/365}-1
$$

L'implementazione restituisce `None` quando:

- $r_{\mathrm{cum}} \leq -1$
- $d < 30$
- il calcolo va in overflow

!!! warning "Salvaguardia dei trenta giorni"

    Un rendimento di una settimana annualizzato a 365 giorni può esplodere in percentuali prive di significato. LibreFolio sopprime quindi l'annualizzazione sotto i 30 giorni e mostra un valore vuoto invece di un CAGR matematicamente corretto ma fuorviante.

```mermaid
xychart-beta
    title "Lo stesso guadagno dell'1 %, annualizzato"
    x-axis "Giorni nella finestra" [7, 14, 30, 90, 180, 365]
    y-axis "Rendimento annualizzato (%)" 0 --> 70
    bar [68.0, 29.6, 12.9, 4.1, 2.0, 1.0]
```

Più breve è la finestra, più una settimana fortunata viene moltiplicata: l'1 % in 7 giorni diventa il 68 % annuo, $(1.01)^{365/7}-1$. Le due barre a sinistra dei 30 giorni sono i valori che LibreFolio non mostra mai.

## 🧾 Vista delle posizioni

Per una posizione aperta in “Le tue posizioni” / riepilogo del portafoglio:

$$
r_{\mathrm{net}} =
\frac{
\mathrm{MarketComponent}
+ \mathrm{Income}
- \mathrm{FeesTaxes}
}{
\mathrm{CostBasis}
}
$$

dove:

$$
\mathrm{MarketComponent} =
\begin{cases}
\mathrm{CurrentValue}-\mathrm{CostBasis}, & \text{esiste il valore di mercato}\\
0, & \text{senza prezzo / valutato al costo}
\end{cases}
$$

Finestra di annualizzazione:

$$
d = t_{\mathrm{report}} - t_{\mathrm{first\ lot\ affecting}}
$$

I tipi di transazione che influiscono sui lotti sono:

$$
\{\text{BUY},\ \text{SELL},\ \text{ADJUSTMENT},\ \text{TRANSFER},\ \text{REWARD}\}
$$

Ciò include successioni in natura, trasferimenti tra broker, ricompense ricevute in natura e posizioni create da rettifiche. Una vecchia individuazione basata solo su BUY/SELL perderebbe quelle posizioni.

## 🪟 Vista del periodo {: #period-view }

Per il contributo di periodo per singolo asset:

$$
\mathrm{PnL}_{period} =
\Delta \mathrm{UGL}
+ \mathrm{Realized}
+ \mathrm{Income}
- \mathrm{FeesTaxes}
$$

La percentuale del periodo, ciascuna delle sue parti e il rendimento annualizzato poggiano su **una sola base**: quanto
valeva la posizione all'inizio, più tutto ciò che vi è entrato durante il periodo.

$$
\mathrm{Base} = |\mathrm{StartValue}| + \sum_{e\,\in\,(t_{\mathrm{from}},\ t_{\mathrm{end}}]} E_e
\qquad
r_{\mathrm{period}} = \frac{\mathrm{PnL}_{period}}{\mathrm{Base}}
$$

| Che cosa entra | Contato a ($E_e$) |
|---|---|
| Un acquisto | il suo costo, in $C^*$, lo stesso da cui si misura il risultato |
| Una vendita che apre o estende uno short | l'incasso, come dimensione |
| Unità da un altro broker del perimetro | il loro valore all'arrivo; il loro costo storico se erano partite prima del periodo |
| Unità ricevute come premio | il loro valore alla ricezione, che è anche un provento |
| Unità ricevute in ogni altro modo | il costo che portano con sé; nulla per le unità gratuite |

Una vendita non toglie nulla alla base, e ricomprare uno short non aggiunge nulla. Quanto è stato comprato fino alla fine di
$t_{\mathrm{from}}$ è già in $\mathrm{StartValue}$.

!!! example "Un acquisto dopo dieci giorni"

    La posizione vale 100 all'inizio. Dieci giorni dopo ne compri altri 900, e alla fine ha perso 200:

    $$
    r_{\mathrm{period}} = \frac{-200}{100 + 900} = -20\%
    $$

    Sul solo valore iniziale si leggerebbe −200 %, una perdita più grande del denaro investito.

Quando il costo di qualcosa che è entrato è sconosciuto, la base è sconosciuta e non c'è percentuale.

??? info "Che cosa questa base non distingue"

    - **Quando è arrivato il denaro.** 900 comprati il secondo giorno e 900 comprati l'ultimo giorno pesano allo stesso modo.
    - **Lo stesso denaro usato due volte.** Compri per 1.000, vendi a 1.100, ricompri a 1.100: la base è 2.100.
    - **Uno short può perdere più del 100 %**, perché la sua perdita non ha un tetto.

Lo stesso asset su più broker ([Globale](../../../../user/dashboard/positions/index.md#global-or-broker)) ha la somma
delle loro basi, ma un trasferimento tra due di essi non è denaro nuovo e non conta nulla.

### 📅 Finestra di annualizzazione

$$
r_{\mathrm{ann}} =
\operatorname{annualize}\left(r_{\mathrm{period}},\ t_{\mathrm{last}}-t_{\mathrm{first}}\right)
$$

Per una posizione detenuta alla fine, $t_{\mathrm{last}} = t_{\mathrm{end}}$ e la finestra parte dal lotto FIFO più vecchio
ancora aperto:

$$
t_{\mathrm{first}}=\max(t_{\mathrm{from}},\ t_{\mathrm{oldest\ open\ lot}})
$$

- **Presso ciascun broker.** Un trasferimento apre un lotto datato al suo arrivo presso il broker ricevente. Uno split
  azionario ridimensiona i lotti aperti e ne conserva le date.
- **Residui trascurabili.** I lotti più vecchi che insieme detengono $10^{-5}$ unità o meno, il residuo che una vendita
  lascia, vengono messi da parte. Le quantità sono alla quota del proprietario sul broker.

### 🔚 Posizioni chiuse nel periodo {: #closed-in-period }

Una posizione è chiusa quando la sua quantità a $t_{\mathrm{end}}$, alla quota del proprietario sul broker, è pari o
inferiore alla soglia di trascurabilità di $10^{-5}$ unità. La base è la stessa; la finestra è il tempo in cui è stata
detenuta all'interno del periodo:

$$
t_{\mathrm{first}} = \max(t_{\mathrm{from}},\ t_{\mathrm{first\ opening}}), \qquad t_{\mathrm{last}} = \text{ultimo giorno in cui la quantità è scesa alla soglia di trascurabilità o sotto}
$$

$t_{\mathrm{first\ opening}}$ è la prima acquisizione della posizione presso quel broker, non quella dell'ultimo lotto: i
giorni a zero tra due chiusure all'interno del periodo restano nella finestra. Se è stata detenuta per meno di 30 giorni, non
ha un rendimento annualizzato (`—`).

Quando delle unità sono uscite in un modo che il risultato non conta, la finestra è l'intero periodo: unità spostate su un
broker fuori dall'ambito, ancora in viaggio a $t_{\mathrm{end}}$, o uscite a un valore che nessuno conosce; oppure uno
short ricomprato con unità ricevute da fuori dell'ambito. Il loro guadagno
manca dal risultato, e una finestra più corta ingrandirebbe ciò che manca. Una posizione aperta dentro il periodo in questo
caso non ha un rendimento annualizzato: l'intero periodo conterebbe giorni in cui non esisteva ancora.

??? example "Esempio: una posizione venduta 90 giorni dopo l'inizio di un periodo di un anno"

    A $t_{\mathrm{from}}$ la posizione vale 1.100 per un costo di 1.000. Tutto viene venduto 90 giorni dopo per 1.250:

    $$
    \mathrm{PnL}_{period} = (0 - 100) + (1{.}250 - 1{.}000) = +150
    \qquad
    r_{\mathrm{period}} = \frac{150}{1{.}100} = 13{,}64\%
    $$

    $$
    r_{\mathrm{ann}} = 1{,}1364^{365/90} - 1 \approx +68{,}0\%
    $$

    I +100 non realizzati con cui era partita escono da $\Delta\mathrm{UGL}$, il realizzato aggiunge +250.

??? example "Esempio: metà venduta, metà trasferita a un altro broker"

    A $t_{\mathrm{from}}$ la posizione detiene 10 unità, del valore di 1.100 per un costo di 1.000. Cinque vengono vendute per
    625; cinque passano a un altro broker del perimetro e valgono 600 quando arrivano:

    $$
    \mathrm{PnL}_{period} = \underbrace{(0 - 100)}_{\Delta\mathrm{UGL}} + \underbrace{(625 - 500)}_{\text{Realizzato}} + \underbrace{(600 - 500)}_{\text{tratto}} = +125
    \qquad
    r_{\mathrm{period}} = \frac{125}{1{.}100} = 11{,}36\%
    $$

    Il broker che ha ricevuto le cinque unità e le ha poi vendute a 660 le conta dal loro valore all'arrivo, nel risultato come
    nella base: $(660 - 500) - (600 - 500) = +60$ su $600$, quindi 10 %.

## 🧬 Lotti FIFO

Il rendimento annualizzato del lotto FIFO è calcolato al netto delle commissioni e delle imposte allocate e include i proventi allocati:

$$
\mathrm{NetTotalPnL}_i =
\mathrm{MarketPnL}_i
+ \mathrm{RealizedPnL}_i
+ \mathrm{Income}_i
- \mathrm{Fees}_i
- \mathrm{Taxes}_i
$$

$$
\mathrm{NetTotalReturn}_i =
\frac{\mathrm{NetTotalPnL}_i}{\mathrm{OpeningValue}_i}
$$

Il valore annualizzato usa `net_total_return`, non il `total_return` lordo:

$$
r_{\mathrm{ann},i} =
\operatorname{annualize}
\left(
\mathrm{NetTotalReturn}_i,\ 
t_{\mathrm{lot\ end}}-t_{\mathrm{opening}}
\right)
$$

dove $t_{\mathrm{lot\ end}}$ è la data di chiusura per i lotti completamente chiusi, altrimenti la data finale dell'analisi.

## 🔗 Correlati

- 🧭 [Risoluzione dei prezzi](price-resolution.md) — fonte delle valutazioni di mercato e di quelle all'origine delle operazioni
- 📉 [ROI semplice](roi.md) — contesto del rendimento di sintesi e a livello di posizione
- 📊 [P&L periodo](period-pnl/index.md) — scomposizione del periodo
- 🔬 [Analisi dei lotti FIFO](../fifo-engine/fifo-lot-analysis/index.md) — metriche nette per lotto
- ⚙️ [Motore del portafoglio](index.md) — modello matematico completo
