# 💸 Asignación de ingresos entre lotes {: #income-allocation-across-lots }

Los dividendos e intereses vinculados a un activo (y el valor de un REWARD, ingreso en especie, asignado como un dividendo) se asignan **de forma prorrateada entre los lotes largos elegibles el día anterior a la fecha del ingreso (D-1)**, y solo entre lotes mantenidos **en el bróker pagador**.

Regla exacta de asignación:

$$
w_i(D) = \frac{\text{EligibleQty}_i(D)}{\sum_j \text{EligibleQty}_j(D)}, \qquad
\text{EligibleQty}_i(D) = \text{OpenQty}_i(D-1)
$$

$$
\text{Income}_i = \text{Convert}(I, ccy, D)\cdot w_i(D)
$$

Donde:

- $I$ = importe del ingreso recibido en la fecha $D$
- $\text{Convert}(I, ccy, D)$ = ingreso convertido a la moneda objetivo en la fecha $D$
- $\text{EligibleQty}_i(D)$ = cantidad del lote $i$ abierta en el **bróker pagador** en $D-1$ (la cantidad que salió de
  ese bróker en tránsito sigue contando como originada allí)
- solo los lotes largos participan en el denominador

La regla de **D-1** mantiene limpio el día de registro: una compra realizada *el mismo* día del ingreso no devenga esa distribución, y un lote vendido el día anterior tampoco. Los lotes elegibles más grandes reciben una parte mayor; los lotes mantenidos en otros brókers, o que aún no son (o ya no son) elegibles, no reciben nada.

El ingreso conserva su signo: una corrección negativa de un dividendo o de un pago de intereses reduce el ingreso del lote, al igual que en el panel.

!!! warning "Cambiado en FIFO v5"

    Las versiones anteriores usaban la propia fecha del ingreso con **todos** los brókers ($\text{OpenQty}_i(t)$ sobre cada lote).
    El motor actual usa la elegibilidad en D-1 limitada al bróker pagador. Si ningún lote es elegible, el ingreso se
    conserva como **ingreso huérfano a nivel de activo** (nunca se descarta, nunca se asigna al lote equivocado).

!!! tip "Regla de conservación"

    Los importes asignados a los lotes suman exactamente el total del evento de ingreso convertido. El ingreso se distribuye, no se crea.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-custody-modal" alt="Modal de detalle del lote — la fila Ingreso del activo muestra el dividendo/interés prorrateado asignado a este lote concreto, junto con la insignia Estimado a coste cuando el valor actual del lote se estima a coste">
</div>

La fila **Ingreso del activo** del modal de detalle del lote es exactamente $\text{Income}_i$ de la fórmula anterior — la porción prorrateada que recibió este lote concreto. Cuando el valor actual del lote se estima a coste — su activo no tiene ningún precio en la fecha final —, el mismo modal muestra también la insignia **Estimado a coste** de la sección anterior.

