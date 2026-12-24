# 🪙 La liquidez en los objetivos

En el [paso Objetivos](routing-targets.md#targets), una fila también puede ser liquidez: la de un bróker en una divisa,
o toda la liquidez sin un objetivo propio.

## 💶 La liquidez como objetivo {: #cash-as-a-target }

**Añadir liquidez** convierte la liquidez de un bróker en una moneda en una fila, como un activo. Dale un objetivo para mantener ahí una
parte del dinero, un min o un max, o ambos. Sin objetivo, la fila solo tiene sus límites y no cuenta para el 100 %.

El objetivo es una parte del dinero del plan, no de tu patrimonio. Para mantener en liquidez el 10 % de tu **patrimonio**, usa el
[Reequilibrador de cartera](../portfolio-rebalancer/index.md).

!!! example "Mantener una parte en liquidez"

    Inviertes 1.000,00 EUR con objetivos del 60 % en el ETF A, del 30 % en el ETF B y del 10 % en la liquidez en EUR de un bróker. Con
    precios que dividen exactamente y sin costes, el plan compra 600,00 de A y 300,00 de B, y deja 100,00 en esa liquidez.

Una **Cuenta externa** solo sirve para pagar a los brókers: no recibe aportaciones. Para mantener parte de una aportación en la liquidez de
esa cuenta, añádela como **Bróker manual**.

Un objetivo sobre una fila de liquidez detiene el cálculo en dos casos, y el mensaje nombra la liquidez:

- el dinero que ya está en esa liquidez no tiene ninguna ruta hacia una compra: desmárcalo en el paso Liquidez, añade una ruta o quita el
  objetivo;
- ningún dinero elegido puede entrar en esa liquidez: elige el dinero que ya hay allí, añade una ruta que llegue a ella o quita el objetivo.

??? info "Redondeo y una banda de efectivo estrecha"

    El redondeo al céntimo puede llevar una entrada de efectivo con una banda muy estrecha ligeramente por encima de su límite. Una nota en el resultado indica entonces cuánto se ha superado.

## 🧺 Toda la liquidez {: #all-the-cash }

**Toda la liquidez** es una sola fila para la liquidez que no tiene un objetivo propio, en cualquier bróker y en cualquier
divisa. Las aportaciones que el plan no ingresa también cuentan en ella. Solo hay una.

Haz clic en **Añadir liquidez**, elige **Toda la liquidez** (*cualquier bróker, cualquier divisa*) y dale un objetivo, un
min o un max. Su objetivo cuenta para el 100 %, como el de cualquier fila.

- Una fila de liquidez al 0 %, o con el objetivo vacío, queda dentro, límites incluidos: su fila indica
  *incluida en «Toda la liquidez»*.
- Una fila de liquidez con un objetivo superior al 0 % queda fuera. **Toda la liquidez** se llama entonces
  **Liquidez · todo lo demás**.
- No mueve nada: su objetivo no pide cambios de divisa ni transferencias, toma el dinero donde está.

**Con un objetivo superior al 0 %, la Base de los objetivos es todo el dinero que elegiste**, también el que está parado
donde no puedes comprar y el que se queda en la cuenta desde la que ingresas. Solo con límites, la base no cambia.

Sus límites se aplican a la liquidez que queda al final del plan, no a lo que se gasta en costes. Su mínimo no se suma a
los mínimos de las filas que contiene: cuenta el mayor de los dos. Esos mínimos interiores no pueden sumar más que su
máximo.

Con un objetivo superior al 0 %, el cálculo se rechaza (*Ninguna liquidez puede recibir este objetivo…*) solo cuando cada
liquidez que podría tener dinero tiene su propia fila con un objetivo y no añades ninguna aportación. Quita una de esas
filas, o **Toda la liquidez**.

!!! example "10 % en liquidez, esté donde esté"

    Eliges 1.500,00 EUR: 1.000,00 donde el plan puede comprar y 500,00 en un bróker donde no se puede comprar nada.
    Los objetivos son del 60 % en el ETF A, del 30 % en el ETF B y del 10 % en **Toda la liquidez**, así que la base es 1.500,00.

    Los 500,00 que quedan allí ya son más que los 150,00 pedidos para la liquidez. Con precios que dividen exactamente y sin
    costes, el plan invierte los 1.000,00 enteros: 725,00 en A y 275,00 en B, cada uno 175,00 por debajo de su valor ideal.

---

<nav class="lf-step-nav" markdown>
[← 2. Rutas y objetivos](routing-targets.md){ .lf-step-nav__prev }
[3. Cambio (solo cuando sea necesario) →](fx.md){ .lf-step-nav__next }
</nav>
