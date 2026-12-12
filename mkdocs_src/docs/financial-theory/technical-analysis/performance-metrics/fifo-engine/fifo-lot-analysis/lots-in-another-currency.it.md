# 💱 Lotti in Un'Altra Valuta {: #lots-in-another-currency }

I due lati di una chiusura vengono convertiti nella valuta di destinazione **ciascuno nella propria valuta, alla propria data**:

- il costo delle unità, nella valuta del lotto, alla data di apertura del lotto — il tasso di acquisto;
- il prezzo di chiusura, nella valuta della transazione di chiusura, alla data di chiusura — il tasso di vendita.

$\text{Convert}(x, ccy, D)$ è l'importo $x$ nella valuta $ccy$ convertito nella valuta di destinazione al tasso della data $D$. Una chiusura di $q$ unità di un lotto LONG aperto il $D_{\text{open}}$ a $\text{LotUnitCost}$ in $ccy_{\text{lot}}$, e chiuso il $D_{\text{close}}$ a $\text{ClosePrice}$ in $ccy_{\text{close}}$, dà:

$$
\text{Closure Proceeds} = \text{Convert}\left(q \cdot \text{ClosePrice},\ ccy_{\text{close}},\ D_{\text{close}}\right)
$$

$$
\text{Closure Cost} = \text{Convert}\left(q \cdot \text{LotUnitCost},\ ccy_{\text{lot}},\ D_{\text{open}}\right)
$$

$$
\text{Closure Realized PnL} = \text{Closure Proceeds} - \text{Closure Cost}
$$

- $\text{ClosePrice}$ è il prezzo unitario di una vendita, nella valuta della vendita, oppure zero, nella valuta del lotto, per una rettifica in uscita, che non ha valore (vedi [Rettifiche in Uscita](../../../../instruments/transaction-types/adjustment.md#outgoing-adjustments)).
- $ccy_{\text{close}}$ non deve necessariamente essere $ccy_{\text{lot}}$: un lotto spostato a un broker di un'altra valuta e venduto lì converte la vendita da quella valuta.
- Un lotto SHORT rispecchia la regola: realizza i proventi della sua vendita di apertura, $\text{Convert}(q \cdot \text{LotUnitCost}, ccy_{\text{lot}}, D_{\text{open}})$, meno il costo dell'acquisto che lo chiude, $\text{Convert}(q \cdot \text{ClosePrice}, ccy_{\text{close}}, D_{\text{close}})$.

Quando un lotto è acquistato e venduto in un'unica valuta, con tassi $r_{\text{open}}$ e $r_{\text{close}}$ alle due date, il suo risultato realizzato si scompone in guadagno di prezzo al tasso di vendita e variazione del tasso di cambio sul costo delle unità vendute:

$$
\text{Closure Realized PnL} = q\,(\text{ClosePrice} - \text{LotUnitCost})\,r_{\text{close}} + q\,\text{LotUnitCost}\,(r_{\text{close}} - r_{\text{open}})
$$

La variazione del tasso di cambio tra acquisto e vendita viene quindi realizzata con le unità, come nella Dashboard, dove i proventi di una vendita vengono convertiti alla sua data e le unità escono al loro costo storico (vedi [PMC](../../weighted-average-cost.md)).

Un tasso mancante rende sconosciuto il P&L realizzato della chiusura, e con esso il $\text{RealizedPnL}$ del lotto: non viene mai calcolato dagli importi nativi.

Il costo di ogni chiusura viene convertito alla data di apertura, come $\text{OriginalCost}$, quindi il P&L di mercato di un lotto LONG è il valore delle sue unità aperte meno il loro costo al tasso di acquisto:

$$
\text{MarketPnL} = \text{PnL} - \text{RealizedPnL} = \text{OpenValue} - \left(\text{OriginalCost} - \sum \text{Closure Cost}\right)
$$

Un lotto LONG completamente chiuso non ha P&L di mercato: i costi delle sue chiusure ammontano al suo $\text{OriginalCost}$, e il suo intero P&L è realizzato.

!!! example "Un lotto in dollari, valuta di destinazione EUR"

    Acquista 1 unità a 100 USD quando 1 USD = 1.00 EUR; vendila a 110 USD quando 1 USD = 0.90 EUR.

    $$
    \text{Closure Proceeds} = 110 \times 0.90 = 99 \text{ EUR}
    \qquad
    \text{Closure Cost} = 100 \times 1.00 = 100 \text{ EUR}
    $$

    $$
    \text{RealizedPnL} = 99 - 100 = -1 \text{ EUR}
    \qquad
    \text{MarketPnL} = \text{PnL} - \text{RealizedPnL} = (99 - 100) - (-1) = 0
    $$

    Il guadagno di prezzo, $10 \times 0.90 = +9$ EUR, è superato dal calo del dollaro sul costo, $100 \times (0.90 - 1.00) = -10$ EUR.

    Convertire il P&L realizzato nativo, 10 USD, al tasso di vendita riporterebbe invece $+9$ EUR realizzati e $-10$ EUR di P&L di mercato su un lotto non più detenuto; il totale, $-1$ EUR, è lo stesso in entrambi i modi.

