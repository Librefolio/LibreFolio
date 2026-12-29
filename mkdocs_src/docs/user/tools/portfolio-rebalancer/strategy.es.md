# 🧠 3. Estrategia y cálculo

Cuánto puede gastar el plan para acercarse a los objetivos, la última comprobación antes del cálculo y qué hace el motor con ello.

## 💱 Cambio (solo cuando sea necesario)

Lo mismo que en el PAC: un tipo de cambio por par de divisas, **Auto** o **Manual**, un **Spread de conversión**, la comprobación de coherencia entre tipos de cambio y la regla de redondeo. Consulta [Cambio](../pac-allocator/fx.md) en el asignador PAC.

## 🧠 Estrategia {: #strategy }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="rebalancer-step-strategy" alt="El paso Estrategia con Invertir y vender elegido: debajo, las cinco opciones de Fidelidad al objetivo, con Equilibrado elegido, y la tabla Coste máximo aceptable, con sumas de dinero en el lugar equivocado, una marcada como referencia, y cuánto puede gastar el plan en cada una con tres niveles de fidelidad">
</div>

Hay dos estrategias:

- **Solo invertir**: usa el efectivo para comprar lo que está por debajo del objetivo. No vende nada.
- **Invertir y vender**: también puede vender, en las rutas donde **Vender** está activado, para acercarse más a los objetivos.

Para estimar los impuestos de las ventas, **Invertir y vender** necesita el **Precio medio de compra** de las posiciones que puede vender, en el paso **Activos**, y tus reglas fiscales, en el paso **Fiscalidad**. Son estimaciones prudentes, no un cálculo fiscal.

Debajo de ellas eliges la **Fidelidad al objetivo**, con las mismas cinco opciones que en el PAC: **Atento a los costes**, **Equilibrado** (la opción predeterminada), **Fiel al objetivo**, **El objetivo ante todo** y **Personalizada**.

Entre todos los planes que respetan tu configuración, el cálculo elige el que tiene la puntuación más baja

$$
J = \lambda\,\frac{D}{F} + C
$$

- $F$ es el total que entra en el plan, la base de los objetivos.
- $D$ es la distancia a los objetivos, considerando cada activo, cada entrada de efectivo con objetivo y la parte del total que no acaba en ninguno de los dos. Esta suma es toda la regla solo cuando el efectivo no tiene ningún objetivo:

    $$
    D = \sum_i \big(V_i - w_i\,F\big)^2 + \sum_c \big(K_c - w_c\,F\big)^2 + N^2,
    \qquad N = F - \sum_i V_i - \sum_c K_c
    $$

    donde $V_i$ es el valor del activo $i$ después del plan (las unidades que tienes
    más las compradas, menos las vendidas, al precio de cotización, sin comisiones ni margen sobre el precio), $K_c$
    el efectivo que queda en la entrada de efectivo $c$, ambos en la divisa de valoración, y $N$
    lo que no acaba en ningún activo ni en ninguna entrada de efectivo con un objetivo propio: el resto
    del efectivo, las aportaciones no utilizadas y el dinero que gasta el plan.

    Con un objetivo sobre el efectivo, el dinero que gasta el plan cuenta como si siguiera en efectivo,
    donde más pesa: pagar una comisión nunca acerca el plan a los objetivos. Con un objetivo $w$ en
    [**Toda la liquidez**](routing-targets.md#targets), el efectivo sin objetivo propio se mide desde
    $w\,F$, no desde cero.

- $C$ es **Costes y comisiones**: lo que te cuesta el plan, es decir, comisiones, spreads de cambio de divisas, márgenes sobre el precio, impuestos de las ventas y redondeo.
- $\lambda$ viene de la fidelidad: $1/4$ para **Atento a los costes**, $1$ para **Equilibrado**, $4$ para **Fiel al objetivo** y, para **Personalizada**, el valor calculado a partir de la cifra que escribas. **El objetivo ante todo** no tiene $\lambda$: el plan primero hace que $D$ sea lo más pequeño posible y, después, entre esos planes, $C$.

La tabla **Coste máximo aceptable** convierte la fidelidad en dinero, como en el PAC, pero sobre $F$: la línea que hay encima dice *Las cifras valen para tu total de* seguido de $F$. Cada fila es una cantidad de dinero en el lugar equivocado $d$: la fila de **referencia** es la cifra redonda más cercana al $5\%$ de $F$, elegida como en el PAC, y las otras filas son una quinta parte, la mitad y el doble de esta. Cada celda es lo máximo que el plan puede gastar para devolver ese dinero a donde los objetivos quieren que esté:

$$
\frac{2\,\lambda\,d^2}{F}
$$

Si devolverlo cuesta más, el plan deja el dinero donde está. Por tanto, la tabla no es un presupuesto que el plan gaste: es el precio por encima del cual el plan prefiere la desviación al coste. **El objetivo ante todo** no tiene columna, porque no tiene máximo. Con **Personalizada**, la cifra que escribas es la celda de la fila de referencia.

Entre los planes con la misma puntuación, el cálculo prefiere el menor número de operaciones (órdenes, depósitos, transferencias y cambios de divisas), después la suma más pequeña de los números de **Prioridad** de las rutas que usa el plan y, por último, un orden fijo de activos y brókers.

## ✅ Revisión, copias y la espera

El paso **Revisión**, la forma en que se marcan y se releen los valores copiados y el panel **Cálculo en curso** funcionan como en el PAC: consulta [Revisión](../pac-allocator/strategy.md#review), [Valores copiados o escritos](../pac-allocator/index.md#copied-or-typed-values) y [Mientras calcula](../pac-allocator/strategy.md#while-it-calculates) en el asignador PAC. Lo mismo vale para la opción de [seguir buscando](../pac-allocator/strategy.md#keep-searching) cuando no se ha demostrado que un plan sea el mejor.

Antes de un cálculo, las posiciones que copiaste y no modificaste se releen desde LibreFolio, igual que los precios, los tipos de cambio y los saldos; una posición copiada que LibreFolio ya no tiene se lee como cerrada, a cero. Una cantidad que hayas modificado se mantiene tal como la escribiste.

## 🧮 Qué hace el motor de cálculo

El motor es el del asignador PAC, con tus posiciones dentro. Sus tres propiedades también se cumplen aquí: compra según los incrementos de cada bróker, sus cifras publicadas proceden de aritmética exacta y nunca presenta un plan no demostrado como óptimo.

Cada cálculo ejecuta **tres búsquedas**, cada una con su propio punto de partida aleatorio. Un plan se marca como **Óptimo demostrado** solo cuando al menos dos de ellas cerraron su búsqueda en el mismo mejor valor; de lo contrario, el mejor plan encontrado se publica como **Óptimo local**. Del mismo modo, **Inviabilidad demostrada** requiere dos búsquedas que hayan llegado a ese veredicto. Cada búsqueda tiene un límite de tiempo, hoy 30 segundos, de nuevo completo en cada ronda más. En un servidor con menos de tres procesadores utilizables, las búsquedas se ejecutan por turnos, por lo que la espera puede ser mayor.

---

<nav class="lf-step-nav" markdown>
[← 2. Rutas y objetivos](routing-targets.md){ .lf-step-nav__prev }
[4. Leer el resultado →](result.md){ .lf-step-nav__next }
</nav>
