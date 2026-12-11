# 💱 Lotes en otra moneda {: #lots-in-another-currency }

Los dos componentes de un cierre se convierten a la moneda objetivo **cada uno en su propia moneda, en su propia fecha**:

- el coste de las unidades, en la moneda del lote, en la fecha de apertura del lote — el tipo de cambio de compra;
- el precio de cierre, en la moneda de la transacción de cierre, en la fecha de cierre — el tipo de cambio de venta.

$\text{Convert}(x, ccy, D)$ es el importe $x$ en la moneda $ccy$ convertido a la moneda objetivo al tipo de la fecha $D$. Un cierre de $q$ unidades de un lote LONG abierto en $D_{\text{open}}$ a $\text{LotUnitCost}$ en $ccy_{\text{lot}}$, y cerrado en $D_{\text{close}}$ a $\text{ClosePrice}$ en $ccy_{\text{close}}$, da:

$$
\text{Closure Proceeds} = \text{Convert}\left(q \cdot \text{ClosePrice},\ ccy_{\text{close}},\ D_{\text{close}}\right)
$$

$$
\text{Closure Cost} = \text{Convert}\left(q \cdot \text{LotUnitCost},\ ccy_{\text{lot}},\ D_{\text{open}}\right)
$$

$$
\text{Closure Realized PnL} = \text{Closure Proceeds} - \text{Closure Cost}
$$

- $\text{ClosePrice}$ es el precio unitario de una venta, en la moneda de la venta, o cero, en la moneda del lote, para un ajuste saliente, que no tiene valor (véase [Ajustes salientes](../../../../instruments/transaction-types/adjustment.md#outgoing-adjustments)).
- $ccy_{\text{close}}$ no tiene por qué ser $ccy_{\text{lot}}$: un lote trasladado a un bróker de otra moneda y vendido allí convierte la venta desde esa moneda.
- Un lote SHORT refleja la regla: realiza el producto de su venta de apertura, $\text{Convert}(q \cdot \text{LotUnitCost}, ccy_{\text{lot}}, D_{\text{open}})$, menos el coste de la compra que lo cierra, $\text{Convert}(q \cdot \text{ClosePrice}, ccy_{\text{close}}, D_{\text{close}})$.

Cuando un lote se compra y se vende en una sola moneda, con tipos de cambio $r_{\text{open}}$ y $r_{\text{close}}$ en las dos fechas, su resultado realizado se descompone en la ganancia de precio al tipo de cambio de venta y la variación del tipo de cambio sobre el coste de las unidades vendidas:

$$
\text{Closure Realized PnL} = q\,(\text{ClosePrice} - \text{LotUnitCost})\,r_{\text{close}} + q\,\text{LotUnitCost}\,(r_{\text{close}} - r_{\text{open}})
$$

La variación del tipo de cambio entre la compra y la venta se realiza, por tanto, con las unidades, como en el panel, donde el producto de una venta se convierte en su fecha y las unidades salen a su coste histórico (véase [PMC](../../weighted-average-cost.md)).

Un tipo de cambio ausente deja el P&L realizado del cierre como desconocido, y con él el $\text{RealizedPnL}$ del lote: nunca se calcula a partir de los importes nativos.

El coste de cada cierre se convierte en la fecha de apertura, como $\text{OriginalCost}$, por lo que el P&L de mercado de un lote largo es el valor de sus unidades abiertas menos su coste al tipo de cambio de compra:

$$
\text{MarketPnL} = \text{PnL} - \text{RealizedPnL} = \text{OpenValue} - \left(\text{OriginalCost} - \sum \text{Closure Cost}\right)
$$

Un lote largo totalmente cerrado no tiene P&L de mercado: los costes de sus cierres suman su $\text{OriginalCost}$, y todo su P&L está realizado.

!!! example "Un lote en dólares, moneda objetivo EUR"

    Compra 1 unidad a 100 USD cuando 1 USD = 1.00 EUR; véndela a 110 USD cuando 1 USD = 0.90 EUR.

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

    La ganancia de precio, $10 \times 0.90 = +9$ EUR, se ve superada por la caída del dólar sobre el coste, $100 \times (0.90 - 1.00) = -10$ EUR.

    Convertir el P&L realizado nativo, 10 USD, al tipo de cambio de venta informaría en cambio de $+9$ EUR realizados y $-10$ EUR de P&L de mercado sobre un lote que ya no se mantiene; el total, $-1$ EUR, es el mismo en ambos casos.

