# ⏱️ TWRR (Tasa de rentabilidad ponderada por tiempo)

## 💡 ¿Qué es?
TWRR mide el **rendimiento "puro"** de los activos y la estrategia que has elegido (el mercado), ignorando por completo el momento y el tamaño de tus depósitos o retiros.

LibreFolio detecta los cortes externos de subperiodos a partir de las variaciones de la línea base de capital. Esto incluye el capital de AJUSTE/TRANSFERENCIA en especie valorado, por lo que los activos aportados como capital inicial se tratan como capital del inversor que entra en la cartera, no como rendimiento del mercado. Un AJUSTE saliente no tiene valor y no constituye un flujo ([Capital depositado — Ajustes salientes](deposited-capital/outgoing-adjustments.md#outgoing-adjustments)): el valor de sus unidades sale del NAV y el rendimiento del día lo interpreta como una pérdida.

Es la métrica estándar que utilizan los fondos de inversión y los ETF, ya que los gestores de fondos no tienen control sobre cuándo los clientes depositan o retiran capital; deben evaluarse únicamente por la rentabilidad de las inversiones subyacentes.

---

## 🧩 ¿Qué es un subperiodo?
Para aislar el rendimiento de los activos del momento en que se producen los flujos de efectivo, TWRR divide la línea temporal de evaluación en intervalos más pequeños llamados **subperiodos**.

Un **subperiodo** es un intervalo continuo de tiempo entre dos flujos de efectivo externos consecutivos (depósitos o retiros).

Por definición:
* Un nuevo subperiodo comienza inmediatamente después de cualquier flujo de efectivo externo.
* Durante cualquier subperiodo dado, **no se añade ni se retira capital externo** de la cartera.
* En consecuencia, cualquier cambio en el valor de la cartera durante un subperiodo se debe por completo al rendimiento de los activos (fluctuaciones de precios, dividendos, intereses).

---

## 🧮 Cómo funciona
TWRR calcula la tasa de rentabilidad de cada subperiodo de forma individual y luego las encadena (multiplica) entre sí.

$$
R_{\text{TWRR}} = \prod_{i=1}^{n} (1 + r_i) - 1 = (1 + r_1) \times (1 + r_2) \times \dots \times (1 + r_n) - 1
$$

**Descripción de las variables:**

* $r_i$ = La tasa de rentabilidad del subperiodo $i$.
* $n$ = El número total de subperiodos.

---

## 🛒 Un día con dinero nuevo y una compra {: #new-money-day }

LibreFolio conoce un solo valor por día, el del cierre. Cuando depositas y compras el mismo día, el precio puede moverse
entre tu compra y el cierre. Ese movimiento corresponde a todo el dinero en juego después de la compra, incluido el
dinero nuevo.

Por eso el día se corta en dos en la compra, y las dos rentabilidades se multiplican:

$$
r = \left(1 + \frac{V_1 - F - G - V_0}{V_0}\right) \times \frac{V_1}{V_1 - G} - 1
$$

* $V_0$, $V_1$ = el valor de la cartera al cierre de ayer y de hoy.
* $F$ = el depósito neto del día.
* $G$ = lo que ganaron las compras del día desde el precio que pagaste hasta el cierre, menos los costes del día: las
  comisiones y los impuestos enlazados a esas compras, a un depósito o a nada, y lo que un cambio de divisa perdió frente al tipo del
  día.

!!! example "Un depósito grande junto a un saldo pequeño"

    Tienes 50 € en efectivo. Hoy depositas 5.000 €, compras 50 participaciones a 100 €, y cierran a 98 €: una pérdida de
    100 € sobre 5.050 €. Entonces $V_1 = 4\,950$, $G = -100$, y la rentabilidad del día es
    $4\,950 / 5\,050 - 1 = -1{,}98\,\%$. Dividir la pérdida entre los 50 € del día anterior daría -200 %.

En un día sin depósito neto, o cuyas compras no ganaron nada al cierre, $r$ es el simple
$(V_1 - F - V_0) / V_0$.

??? info "Lo que un solo valor por día no puede decir"

    - **Qué dinero pagó.** Con un depósito y una compra el mismo día, la regla considera que la compra se hizo después del
      depósito, aunque la haya pagado efectivo más antiguo.
    - **El recorrido del día.** Lo que ya tenías se mide de cierre a cierre, antes de contar la compra. Si compras más de
      una acción al precio de ayer y cierra un 2 % a la baja, la caída cuenta en las dos mitades.
    - **Un coste antiguo.** Una comisión sin [enlace](../../../../user/transactions/linked-charges/index.md) cuenta sobre todo el dinero, aunque fuera del
      dinero antiguo. Tienes 1.000 €, depositas 10.000 € y pagas 10 € de custodia: el día marca -0,09 %. Sin el depósito
      marca -1 %.
    - **Un coste enlazado a una venta o a un dividendo** cuenta con esa operación, sobre el dinero que había antes del
      depósito.

### 🌱 Un día que parte de cero {: #zero-start-day }

El primer día de una cartera, o el día en que llenas una que estaba vacía, no tiene un «antes». Solo cuenta la segunda
mitad:

$$
r = \frac{V_1}{V_1 - G} - 1
$$

!!! example "El primer día"

    Depositas 5.000 € y compras 50 participaciones a 100 €; cierran a 98 €. La rentabilidad del día es
    $4\,900 / 5\,000 - 1 = -2\,\%$, y la línea del TWRR parte de ahí, no de 0.

Un día que parte por debajo de cero, con una cartera endeudada, da 0: un porcentaje de una deuda no tiene sentido.

---

??? note "Ejemplo de desarrollo del TWRR"

    ### 🧾 1. El escenario

    * **Día 0:** Inicias tu cartera con un depósito inicial de **1.000 €**.
    * **Día 10:** El mercado sube. Tu cartera ahora vale **1.100 €**. Ese mismo día, depositas otros **500 €** en efectivo.
    * **Día 20:** El mercado cae. Tu cartera termina con un valor final de **1.440 €**.
    
    ### 🧩 2. Desglose de los subperiodos
    La línea temporal se divide en dos subperiodos debido al flujo de efectivo del día 10:
    
    **Subperiodo 1 (del día 0 al día 10):**

    * Valor inicial (\(V_{\text{start}}\)): **1.000 €**
    * Valor final (\(V_{\text{end}}\) antes del flujo de efectivo): **1.100 €**
    * Rentabilidad del subperiodo (\(r_1\)):

    \[
    r_1 = \frac{V_{\text{end}}}{V_{\text{start}}} - 1 = \frac{1\,100}{1\,000} - 1 = +10\,\%
    \]
    
    **Subperiodo 2 (del día 10 al día 20):**

    * Valor inicial (\(V_{\text{start}}\) después del flujo de efectivo): 1.100 € + 500 € de depósito = **1.600 €**
    * Valor final (\(V_{\text{end}}\)): **1.440 €**
    * Rentabilidad del subperiodo (\(r_2\)):

    \[
    r_2 = \frac{V_{\text{end}}}{V_{\text{start}}} - 1 = \frac{1\,440}{1\,600} - 1 = -10\,\%
    \]
    
    ### 🧮 3. Desarrollo del cálculo del TWRR
    Encadenamos las rentabilidades de los subperiodos:
    
    \[
    \begin{aligned}
    R_{\text{TWRR}} &= (1 + r_1) \times (1 + r_2) - 1 \\
    &= (1 + 0{,}10) \times (1 - 0{,}10) - 1 \\
    &= 1{,}10 \times 0{,}90 - 1 \\
    &= 0{,}99 - 1 \\
    &= -1\,\%
    \end{aligned}
    \]
    
    Los activos que elegiste subieron un 10 % y luego bajaron un 10 %, lo que resultó en una rentabilidad neta a nivel de activo de **-1 %**.
    
    ### ⚖️ 4. TWRR frente a ROI simple
    Calculemos el **ROI simple** para el mismo escenario exacto y así ver el contraste:

    * Total de efectivo neto invertido = 1.000 € + 500 € = **1.500 €**
    * Valor final de la cartera = **1.440 €**
    * ROI simple:

    \[
    ROI = \frac{1\,440 - 1\,500}{1\,500} = -4\,\%
    \]
    
    **¿Por qué son diferentes?**

    * **ROI simple (-4 %)** muestra el rendimiento real y sin ajustar de tu cartera. Se ve penalizado porque depositaste 500 € justo antes de una caída del 10 %, lo que hace que tu pérdida sea mayor en términos absolutos.
    * **TWRR (-1 %)** aísla el rendimiento de la estrategia de los activos. Muestra qué habría ocurrido si hubieras invertido una única suma al principio y nunca la hubieras vuelto a tocar.

---

## 🎯 Cuándo usarlo
* Para juzgar la calidad de los **activos y la estrategia que elegiste**, independientemente de tu tasa de ahorro personal o del momento en que realizaste tus aportaciones.
* Para comparar el rendimiento de tu cartera directamente con índices de referencia externos (como el S&P 500 o un ETF de índice).

---

## 🚫 Cuándo no se muestra el TWRR {: #when-no-twrr }

La tarjeta de KPI y la línea de TWRR del gráfico del panel siguen la misma regla: la tarjeta es el último punto de la línea.
Un día no tiene TWRR en cinco casos:

- **Tus deudas superan lo que posees**: la cartera vale menos de cero, y el porcentaje de una deuda no tiene sentido.
- **Se perdió todo**: no queda nada sobre lo que capitalizar las rentabilidades siguientes.
- **La cartera está vacía desde que se abrió el periodo**: nada ha producido todavía una rentabilidad.
- **El periodo no contiene depósitos ni retiros**: por ejemplo, empieza después de tu último movimiento de ese tipo.
- **El valor no se conoce**: un activo no tiene precio ni coste, y el resto no vale nada.

En un día así, la tarjeta muestra `—` y la línea tiene un hueco. El [Efecto timing](timing-effect.md), que necesita el TWRR,
también muestra `—`. La línea se reanuda cuando el valor vuelve a estar por encima de cero.

!!! example "Un día sin precio"

    Tus 1.000 € están todos en un fondo. Lo sustituye uno nuevo, que durante un día no tiene precio y después vale 1.050 €.
    Ese día marca `—`, y el siguiente +5 %. El dinero que metes o sacas en un día así cuenta en el primer día siguiente con un
    valor.

### 🏁 Una cartera que has vaciado {: #emptied }

Cuando vendes todo y retiras el efectivo, el dinero que sacaste dice lo que rindió el último día. Ese día tiene por tanto su
rentabilidad, y la tarjeta y la línea se quedan en esa cifra hasta que vuelvas a depositar. Los días a cero no añaden ganancia
ni pérdida.

!!! example "Vendido por debajo del último precio"

    Un año empieza con una cartera que vale 1.000 €. En noviembre vale 1.050 €; vendes todo por 980 € y los retiras. El TWRR
    del año es −2 %, y sigue siendo −2 % en diciembre.

El primer punto de la línea es siempre 0, el punto del que parte toda rentabilidad del periodo, salvo que el periodo se abra
con un [día que parte de cero](#zero-start-day).

---

!!! tip "Análisis de la diferencia de rendimiento"

    Para entender cómo tus flujos de efectivo personales hicieron que tus rendimientos reales se desviaran del rendimiento puro de la estrategia (TWRR), consulta la página [Efecto timing](timing-effect.md).
