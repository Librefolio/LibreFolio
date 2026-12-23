# 📊 Modelo de efectivo de tres pools {: #three-pool-cash-model }

El gráfico de crecimiento divide el efectivo que mantiene una cartera según su procedencia: el capital que el usuario aportó, o los rendimientos que la cartera generó. Tres pools rastrean esa procedencia:

$$
\mathrm{Cash}(t) \approx \sum_b K_b(t) + \sum_b R_b(t)
$$

| Pool | Ámbito | Significado |
|------|-------|---------|
| $K_b$ | Por bróker | Capital externo que aún está en el bróker $b$ |
| $R_b$ | Por bróker | Rendimientos generados que aún están en el bróker $b$ |
| $W$ | Global | Rendimientos que salieron del sistema (restaurables al volver a depositar) |

```mermaid
flowchart LR
    DEP["DEPOSIT"] -->|"primero W"| R["R_b rendimientos"]
    DEP -->|"el resto"| K["K_b capital"]
    INC["DIVIDEND, INTEREST,<br>ganancia de cambio"] --> R
    R -->|"1.º"| OUT["BUY, FEE, TAX"]
    K -->|"2.º"| OUT
    K -->|"1.º"| WD["WITHDRAWAL"]
    R -->|"2.º"| WD
    WD -->|"parte de rendimientos"| W["W rendimientos retirados"]
    W -.->|"restaurado por el siguiente depósito"| R
```

El gasto toma primero los rendimientos y el capital en último lugar; un retiro hace lo contrario. Los rendimientos retirados se recuerdan en $W$, y el siguiente depósito los restaura primero.

!!! info "Propiedades clave"

    - $\mathrm{CapitalBaseline}$ es la suma histórica de los flujos de efectivo y de capital en especie; $\sum K_b$ es cuánto del efectivo actual es capital externo. Difieren tras una BUY o una SELL.
    - Una BUY en el bróker $b_1$ solo consume $R_{b_1}$, nunca $R_{b_2}$. El efectivo no se teletransporta entre brókers: solo las transferencias explícitas mueven los saldos de los pools.
    - Una transferencia de fondos o una conversión con ambas patas en el ámbito mueve $R$ y $K$ del origen al destino sin tocar $W$. Cualquier brecha entre las dos patas —otra divisa, el tipo de otro día, otra participación— es un resultado.
    - Una pata de efectivo cuya otra pata está fuera del ámbito, o que ha perdido su pareja, mueve los pools como un DEPÓSITO o un RETIRO por su importe ([ejemplo E](#e-cash-from-outside-the-view)).
    - Un resultado de cambio sobre el efectivo en divisa extranjera va a $R_b$; una pérdida mayor que $R_b$ sale de $K_b$, como lo hace una FEE. $\mathrm{CapitalBaseline}$ no se mueve ([abajo](#exchange-result-on-foreign-cash)).
    - Lo que ingresa una **venta en corto** va a $K_b$: se debe hasta que se recompran las unidades. La recompra lo saca de $K_b$, y solo la ganancia o la pérdida va a $R_b$.

---

## 📐 Reglas de actualización por bróker {: #6-three-pool-cash-model-per-broker-k_b-r_b-w }

*§6 del modelo del [Motor de cartera](index.md).*

$K$ y $R$ se mantienen **por bróker** $b$; $W$ es global, ya que lo que contiene ha salido por completo del sistema.

### 🔁 Una transacción a la vez, en orden de fecha {: #update-rules-per-transaction-on-broker-b-chronological }

| Icono y tipo | Fórmulas de actualización | Lógica y descripción |
|:---:|---|---|
| ![](../../../../static/icons/transactions/deposit.png){: width="24" }<br>**DEPÓSITO**<br>$D > 0$ | $r = \min(D,\, W)$<br>$R_b \mathrel{+}= r$<br>$W \mathrel{-}= r$<br>$K_b \mathrel{+}= D - r$ | Restaura primero los rendimientos retirados previamente desde el rastreador global $W$, y luego añade el resto al capital $K_b$. |
| ![](../../../../static/icons/transactions/withdrawal.png){: width="24" }<br>**RETIRO**<br>$X > 0$ | $k = \min(X,\, K_b)$<br>$K_b \mathrel{-}= k$<br>$\rho = \min(X - k,\, R_b)$<br>$R_b \mathrel{-}= \rho$<br>$W \mathrel{+}= \rho$ | Consume primero el capital $K_b$ y luego mueve los rendimientos restantes $\rho$ al rastreador global $W$. |
| ![](../../../../static/icons/transactions/dividend.png){: width="24" } ![](../../../../static/icons/transactions/interest.png){: width="24" }<br>**DIVIDENDO / INTERÉS**<br>$I > 0$ | $R_b \mathrel{+}= I$ | Los rendimientos incrementan directamente el fondo de rendimientos $R_b$. |
| ![](../../../../static/icons/transactions/fee.png){: width="24" } ![](../../../../static/icons/transactions/tax.png){: width="24" }<br>**COMISIÓN / IMPUESTO**<br>$F > 0$ | $R_b \mathrel{-}= F$<br>$\text{si } R_b < 0\text{: } K_b \mathrel{+}= R_b,\; R_b = 0$ | Consume primero los rendimientos $R_b$; si $R_b$ se vuelve negativo, se drena del capital $K_b$. |
| ![](../../../../static/icons/transactions/buy.png){: width="24" }<br>**COMPRA**<br>$B > 0$ | $\rho = \min(B,\, R_b)$<br>$R_b \mathrel{-}= \rho$<br>$K_b \mathrel{-}= (B - \rho)$ | Consume primero los rendimientos $R_b$ y luego drena el resto del capital $K_b$. |
| ![](../../../../static/icons/transactions/sell.png){: width="24" }<br>**VENTA** | $G = P - C$<br>$K_b \mathrel{+}= C$<br>$R_b \mathrel{+}= G$<br>$\text{si } R_b < 0\text{: } K_b \mathrel{+}= R_b, \quad R_b = 0$ | El coste base $C = |q_s| \cdot w_{\text{pre}}$ vuelve al capital $K_b$; la ganancia $G$ va a los rendimientos $R_b$ (si $G < 0$, se comporta como una comisión).<br><br>!!! warning "Orden crítico"<br><br> $C$ debe calcularse **antes** de que se reduzca el fondo del PMC (de lo contrario, una venta total daría $C = 0$). |
| ![](../../../../static/icons/transactions/cash-transfer.png){: width="24" } ![](../../../../static/icons/transactions/fx-conversion.png){: width="24" }<br>**TRANSFERENCIA DE FONDOS / CONVERSIÓN FX**<br>(Interna, $s \to d$, $X > 0$ sale, $Y > 0$ llega) | **Tramo de salida ($s$):**<br>$\rho = \min(X,\, R_s)$<br>$R_s \mathrel{-}= \rho$<br>$\kappa = X - \rho$<br>$K_s \mathrel{-}= \kappa$<br><br>**Tramo de llegada ($d$):**<br>$K_d \mathrel{+}= \kappa$<br>$R_d \mathrel{+}= \rho + (Y - X)$<br>$\text{si } R_d < 0\text{: } K_d \mathrel{+}= R_d,\; R_d = 0$ | La salida toma primero los rendimientos $R_s$ y luego el capital $K_s$. La llegada devuelve lo que la salida tomó de cada fondo. $X$ e $Y$ están en $C^*$ al tipo de cambio de la fecha de cada tramo, cada uno ponderado por la participación de propiedad de su bróker, por lo que pueden diferir: el diferencial de una conversión frente al tipo de referencia, el movimiento del tipo mientras el efectivo viaja, dos brókers con participaciones distintas. Ningún tramo es un flujo externo, así que la línea base de capital no se mueve y el P&L total ya cuenta la brecha $Y - X$: es un **resultado**, registrado como el [resultado de cambio sobre el efectivo en reposo](#exchange-result-on-foreign-cash) —una ganancia para los rendimientos, una pérdida que se carga primero a los rendimientos y luego al capital, como una COMISIÓN. Con $Y = X$: $K_d \mathrel{+}= \kappa$, $R_d \mathrel{+}= \rho$.<br>Una CONVERSIÓN FX tiene ambos tramos en el mismo bróker ($s = d$), en dos monedas.<br>El rastreador global $W$ **nunca** se toca (el capital permanece dentro del sistema). |
| ![](../../../../static/icons/transactions/cash-transfer.png){: width="24" } ![](../../../../static/icons/transactions/fx-conversion.png){: width="24" }<br>**TRANSFERENCIA DE FONDOS / CONVERSIÓN FX**<br>(Tramo externo o huérfano en $b$: llega $Y > 0$, o sale $X > 0$) | **Entrante ($Y$), como un DEPÓSITO:**<br>$r = \min(Y,\, W)$<br>$R_b \mathrel{+}= r$<br>$W \mathrel{-}= r$<br>$K_b \mathrel{+}= Y - r$<br><br>**Saliente ($X$), como un RETIRO:**<br>$k = \min(X,\, K_b)$<br>$K_b \mathrel{-}= k$<br>$\rho = \min(X - k,\, R_b)$<br>$R_b \mathrel{-}= \rho$<br>$W \mathrel{+}= \rho$ | Un tramo cuyo otro tramo está en un bróker fuera de $S$, o que ha perdido su pareja —el enlace borrado, o la fila emparejada eliminada—, es un flujo externo: la línea base de capital lo cuenta por su importe, como un depósito o un retiro. Sus fondos se mueven como lo harían ese depósito o ese retiro: una llegada restaura primero los rendimientos retirados $W$ en $R_b$, el resto es capital $K_b$; una salida toma primero el capital $K_b$ y luego los rendimientos $R_b$, que van a $W$. A diferencia de un par interno, este tramo **sí** toca $W$, y no registra ni recoge ningún reparto. |

!!! example "Una conversión con diferencial, y dos participaciones"

    Con $C^* = \mathrm{EUR}$, un bróker con $K = 1000$, $R = 300$ convierte 650 EUR en 715 USD a un tipo de referencia de 0.92 EUR por USD ($Y = 657.80$). Después $K = 1000$ y $R = 307.80$: el capital sigue siendo igual a lo depositado, y el diferencial de 7.80 es un resultado.

    Entre brókers con participaciones distintas, $A$ al 100 % enviando 400 a $B$ al 50 % da $X = 400$, $Y = 200$: una pérdida de 200, primero con cargo a los rendimientos.

Cada salida registra su reparto $(\rho, X)$ hasta que su llegada lo recoge, una sola vez.

- **Salida desconocida.** Una llegada sin reparto registrado, o con $X = 0$, va íntegramente a $K_d$.
- **Mismo día.** Cuando ambas patas caen el mismo día, la llegada se aplica después de los demás movimientos de ese día, cualesquiera que sean sus ids de transacción, de modo que siempre encuentra el reparto de su salida.
- **No interna.** Una transferencia o conversión cuya otra pata está fuera de $S$, o que ha perdido su pareja, no sigue esta regla: mueve los pools como un DEPÓSITO o un RETIRO (la última fila de la tabla).

!!! example "Efectivo desde fuera de la vista de $B$"

    En una vista del bróker $B$ solo, $650$ que llegan desde un bróker $A$ fuera de la vista hacen que un $B$ vacío mantenga $K_B = 650$, $R_B = 0$. Un $B$ que mantiene $K_B = 100$, $R_B = 100$ termina en $K_B = 750$, $R_B = 100$.

    Si ese $B$ envía en cambio $150$ fuera de la vista, conserva $K_B = 0$, $R_B = 50$, y $W = 50$.

    La siguiente entrada —un depósito u otra pata desde fuera— restaura esos $50$ en $R_B$ primero, y una BUY posterior gasta $R_B$ primero, como de costumbre. En la vista de $A$ y $B$ juntos, el mismo par es interno y sigue la regla anterior.

Si las fechas de salida y llegada difieren, la transferencia está en tránsito: se resta de $s$ el día de salida y se suma a $d$ el día de llegada. Entre esas fechas, $\sum K_b + \sum R_b < \mathrm{Cash}_{\text{like}}$ por el importe en tránsito —la conciliación de abajo lee ese efectivo con la mezcla actual de los fondos hasta que la llegada devuelve el reparto de la salida.

### 💱 Resultado de cambio sobre el efectivo en moneda extranjera {: #exchange-result-on-foreign-cash }

Cada movimiento de efectivo entra en el efectivo del bróker, y en sus pools, al tipo de cambio de su propia fecha; el saldo mantenido después sigue el tipo de cambio ([§5](portfolio-aggregation.md#5-portfolio-aggregation)).

En cada día $t$ en que cambia el tipo de cambio de una divisa extranjera mantenida como efectivo en $S$ —incluido su primer tipo conocido—, cada bróker $b$ que mantiene efectivo en divisa extranjera se revalúa. Esto ocurre después de los movimientos de efectivo de ese día y antes de que las transacciones de ese día actualicen los pools:

$$
\varepsilon_b(t) = \sum_{c} N_{b,c}(t) \cdot \mathrm{fx}(c, C^*, t) - \mathrm{Cash}^{\text{replay}}_b(t)
$$

$$
\mathrm{Cash}^{\text{replay}}_b \mathrel{+}= \varepsilon_b, \qquad
R_b \mathrel{+}= \varepsilon_b, \qquad
\text{si } R_b < 0\text{: } K_b \mathrel{+}= R_b,\; R_b = 0
$$

$\mathrm{Cash}^{\text{replay}}_b(t)$ es el efectivo que la reproducción arrastra para $b$: su valor en la revaluación anterior más cada movimiento posterior al tipo de cambio de su propia fecha. Una ganancia va a los rendimientos; una pérdida consume primero los rendimientos y luego el capital, exactamente igual que una FEE.

La línea base de capital no se mueve. Un resultado de cambio es un resultado, no una contribución, así que está en el NAV, el P&L total, el ROI, el TWRR y el MWRR, nunca en el capital depositado.

### 🧮 Agregación para la salida

$$
\mathrm{CashFromCapital}(t) = \sum_{b \in S} K_b(t)
$$

$$
\mathrm{CashFromReturns}(t) = \sum_{b \in S} R_b(t)
$$

### ⚖️ Invariante de conciliación

$$
\mathrm{Cash}_{\text{like}}(t) \approx \sum_{b \in S} K_b(t) + \sum_{b \in S} R_b(t)
$$

Ambos fondos se limitan primero a cero por bróker. Si los fondos no están vacíos y la desviación sigue superando $0.01$, los fondos **sumados** se escalan a $\mathrm{Cash}_{\text{like}}$, el efectivo más el efectivo en tránsito —un escalado agregado, no por bróker, con cada resultado limitado a cero como mínimo:

$$
\mathrm{CashFromCapital}(t) = \sum_{b \in S} K_b(t) \cdot \frac{\mathrm{Cash}_{\text{like}}(t)}{\sum_{b \in S} K_b(t) + \sum_{b \in S} R_b(t)}, \qquad
\mathrm{CashFromReturns}(t) = \mathrm{Cash}_{\text{like}}(t) - \mathrm{CashFromCapital}(t)
$$

En caso contrario, $\mathrm{CashFromCapital}(t) = \min\bigl(\sum_b K_b(t),\, \mathrm{Cash}_{\text{like}}(t)\bigr)$ y $\mathrm{CashFromReturns}$ es el resto, limitado a cero como mínimo. Los resultados de cambio sobre el efectivo en reposo se registran en los fondos (arriba); el escalado absorbe dos desviaciones:

- **Efectivo en tránsito.** La salida ha abandonado los pools, mientras que $\mathrm{Cash}_{\text{like}}$ sigue contando el efectivo en tránsito, y el movimiento de su tipo de cambio mientras viaja. Por tanto $\sum K_b + \sum R_b < \mathrm{Cash}_{\text{like}}$, y hasta la llegada la escala lee ese efectivo con la mezcla actual de los pools.
- **Efectivo negativo (descubierto).** Ambos fondos se limitan a cero por bróker, así que un bróker cuyo efectivo baja de cero deja fondos que ya no suman su efectivo —también en los días siguientes, ya que se conservan los valores limitados.

!!! example "650 en tránsito"

    Un bróker con $K = 1000$, $R = 300$ envía $650$ en $C^*$ a un bróker vacío de $S$. Conserva $K = 650$, $R = 0$; la escala es $1300 / 650 = 2$, así que durante el tránsito $\mathrm{CashFromCapital} = 1300$ y $\mathrm{CashFromReturns} = 0$. Al llegar, el reparto vuelve: $1000$ y $300$.

---

## 📝 Ejemplos resueltos

### 🧾 A — Depósito → Compra → Venta con ganancia

| Paso | Tx | $K$ | $R$ | Efectivo |
|------|----|-----|-----|------|
| 1 | DEPOSIT 1.000 € | 1.000 | 0 | 1.000 |
| 2 | BUY 1.000 € | 0 | 0 | 0 |
| 3 | SELL P=1.200 €, C=1.000 € | 1.000 | 200 | 1.200 |

TotalPnL = 1.200 − 1.000 = **+200 €** ✓

### 💸 B — Dividendo y luego retiro

| Paso | Tx | $K$ | $R$ | $W$ | Efectivo |
|------|----|-----|-----|-----|------|
| 1 | DEPOSIT 1.000 € | 1.000 | 0 | 0 | 1.000 |
| 2 | DIVIDEND 50 € | 1.000 | 50 | 0 | 1.050 |
| 3 | WITHDRAWAL 100 € (K primero) | 900 | 50 | 0 | 950 |
| 4 | WITHDRAWAL 950 € (K=900→0, R=50→0, W+=50) | 0 | 0 | 50 | 0 |
| 5 | RE-DEPOSIT 30 € (restaura min(30,W=50)=30) | 0 | 30 | 20 | 30 |

Tras el paso 5: Efectivo=30, K=0, R=30 ✓ (rendimientos restaurados desde W)

### 🧪 C — Regresión de venta completa {: #c-full-sell-regression }

| Paso | Tx | $K$ | $R$ | Efectivo |
|------|----|-----|-----|------|
| 1 | DEPOSIT 1.000 €, BUY 1@1.000 € | 0 | 0 | 0 |
| 2 | SELL 1@1.005 € (C=1000, G=5) | 1.000 | 5 | 1.005 |

El capital vuelve correctamente a $K$; solo 5 € de ganancia a $R$. **No** los 1.005 € completos a $R$.

### 💱 D — Dólares mantenidos mientras se mueve el tipo

Un bróker, divisa de informe EUR, tipos en EUR por USD; $\varepsilon$ es el [resultado de cambio sobre el efectivo](#exchange-result-on-foreign-cash).

| Paso | Evento | $\varepsilon$ | $K$ | $R$ | Efectivo | TotalPnL |
|------|-------|---------------|-----|-----|------|----------|
| 1 | DEPOSIT 1.000 USD a 0,90 | — | 900 | 0 | 900 | 0 |
| 2 | El tipo sube a 0,95 | +50 | 900 | 50 | 950 | +50 |
| 3 | El tipo cae a 0,85 ($R$ = 50 − 100, $K$ absorbe −50) | −100 | 850 | 0 | 850 | −50 |
| 4 | BUY por 1.000 USD a 0,85 (850 €) | — | 0 | 0 | 0 | MV − 900 |

El CapitalBaseline se mantiene en 900 € durante todo el proceso: los resultados de cambio son ganancias y pérdidas, no capital. Tras el paso 4, TotalPnL es el valor de mercado MV del título menos los 900 € depositados —−50 el día de la compra si MV es igual a los 850 € pagados.

### 🔀 E — Efectivo desde fuera de la vista {: #e-cash-from-outside-the-view }

La vista del bróker $B$ por sí solo; el bróker $A$ está fuera de ella, así que cada transferencia de fondos entre ellos es un flujo externo de la vista, como en [Vistas filtradas](deposited-capital/filtered-views.md#filtered-views).

| Paso | Tx en $B$ | $K$ | $R$ | $W$ | Efectivo |
|------|-----------|-----|-----|-----|------|
| 1 | DEPOSIT 100 €, INTEREST 100 € | 100 | 100 | 0 | 200 |
| 2 | CASH\_TRANSFER 150 € a $A$, como un WITHDRAWAL (K=100→0, R=100→50, W+=50) | 0 | 50 | 50 | 50 |
| 3 | CASH\_TRANSFER 100 € desde $A$, como un DEPOSIT (restaura min(100,W=50)=50, los otros 50 a K) | 50 | 100 | 0 | 150 |
| 4 | BUY 100 € (R primero) | 50 | 0 | 0 | 50 |

La compra del paso 4 son todos rendimientos reinvertidos, nada de capital nuevo. Lo mismo vale para una pata de transferencia que ha perdido su pareja, en todas las vistas. En la vista de $A$ y $B$ juntos, ambas transferencias son parejas internas y mueven los pools de un bróker al otro, sin tocar $W$.

---

## ⚙️ Implementación

El modelo de 3 pools se ejecuta en un **único bucle por transacción** (dirigido por eventos, no por delta diario):

1. Tome el paso de la transacción en el pool de PMC de su posición, calculado antes de la repetición histórica —para una SELL, el coste que elimina ($C$ = PMC previo a la venta × cantidad vendida, a tipos históricos)
2. Actualice K/R/W según las reglas del tipo de transacción, con ese $C$ para una SELL

La serie de entrada de ROI/TWRR/MWRR se deriva de los cambios día a día en `cumulative_external_cash_flow`, la base de capital. No se deriva del campo `external_cash_flow`, que solo contiene efectivo.
