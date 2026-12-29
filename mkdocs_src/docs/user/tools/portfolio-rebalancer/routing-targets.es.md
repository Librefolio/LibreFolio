# 🔀 2. Rutas y objetivos

Dónde puede comprarse cada activo y qué proporción de toda la cartera debe alcanzar.

## 🔀 Rutas

Lo mismo que en el PAC: para cada bróker, elige qué activos puede comprar y,
solo donde los necesites, una **compra mínima**, una **compra máxima**, una
**prioridad** y un **margen sobre el precio**. Consulta
[Rutas](../pac-allocator/routing-targets.md#routing) en el asignador PAC.

Una ruta nunca fuerza una compra: la **compra mínima** solo se aplica si el plan
compra allí. Para que el plan alcance un valor determinado de un activo, asigna al propio activo un mínimo en la columna **Límites** del paso **Objetivos** (consulta
[Objetivos](#targets)).

## ⚖️ Objetivos {: #targets }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="rebalancer-step-targets" alt="El paso Objetivos del Reequilibrador: la nota sobre qué escribir en la columna Límites; para cada activo su peso de hoy, su porcentaje objetivo y sus campos min y max, con un máximo de 9000 en Apple; y la fila Total al 100 %, con el máximo de los límites">
</div>

Aquí los objetivos reparten el **total que entra en el plan**, que el paso nombra
en su primera línea: las posiciones al precio de hoy, más el efectivo y las
aportaciones que hayas elegido. Llamémoslo $F$. Un objetivo $w_i$ por fila, en porcentaje,
y los objetivos deben sumar exactamente $100\%$:

$$
\sum_i w_i = 100\%
$$

El valor ideal de una fila al final del plan es $w_i\,F$.

Las filas son los activos y, si las añades, las **entradas de efectivo**.
**Añadir liquidez** convierte el efectivo de un bróker en una
divisa en una fila de los objetivos, con un objetivo y límites, como un activo.
Su objetivo cuenta dentro del $100\%$. Así es como mantienes a propósito parte
de la cartera en efectivo: el dinero que no termina ni en un activo ni en una
fila con objetivo cuenta como fuera de objetivo.

**Toda la liquidez**, una opción de **Añadir liquidez**, es una sola fila para todo el
efectivo sin un objetivo propio: su objetivo dice *mantén en efectivo esta parte de
la cartera, esté donde esté*. Funciona
[como en el PAC](../pac-allocator/cash-targets.md#all-the-cash), salvo que la
base ya lo incluye todo, así que no se le añade nada.

!!! example "10 % en efectivo"

    El total que entra en el plan es 10.000,00 EUR, con objetivos del 60 % en el
    ETF A, del 30 % en el ETF B y del 10 % en **Toda la liquidez**. El plan busca
    mantener 1.000,00 EUR en efectivo, en cualquier bróker.

Una columna **Ahora** muestra el peso de cada fila hoy sobre ese mismo total,
solo a título informativo: no es un objetivo. En **Toda la liquidez** es el peso
de hoy de ese efectivo. Sin esa fila, el efectivo sin entrada no tiene
fila, así que **Ahora** puede sumar menos de $100\%$: la fila **Total** indica
entonces cuánto pesa hoy ese efectivo sobre el total.

**Equilibrar todo**, **Equilibrar al 100 %**, el equilibrio de las filas seleccionadas y
**Copiar la distribución actual** funcionan como en el PAC. **Copiar la distribución actual**
solo pondera los activos, no el efectivo, y deja los objetivos de las entradas
de efectivo tal como están.

La columna **Límites** contiene un mínimo y un máximo del valor de cada fila al
final del plan, como en el PAC, pero un porcentaje se calcula sobre $F$: `35%` significa
$35\%$ del total que entra en el plan. Un campo vacío no establece ningún límite. Un límite
es una restricción estricta: el plan no termina fuera de él, salvo que el redondeo al
céntimo pueda hacer que una entrada de efectivo con una banda muy estrecha se pase ligeramente de su límite,
y una nota en el resultado indica entonces en cuánto se ha superado. **Revisa los límites** y la
fila **Total** funcionan como en el PAC, sobre el mismo total.

El valor al final del plan incluye lo que ya tienes y, con
**Solo invertir**, no se vende nada. Así, un mínimo sobre un activo hace que el plan compre
solo cuando ese mínimo está por encima del valor actual del activo, y un máximo por debajo del valor
actual del activo no deja ningún plan posible.

### 🚫 No comprar nunca un activo {: #never-buy }

Como en el PAC, un objetivo del 0 % o un campo vacío no impide que el plan
[compre un activo con el dinero que sobra](../pac-allocator/routing-targets.md#never-buy).

- **No tienes ninguno**: ponle un máximo de `0`.
- **Ya tienes**: exclúyelo en cada bróker en **Rutas**, para que no se compre más. Un máximo de `0` pediría venderlo todo: con
  **Solo invertir** no hay entonces ningún plan.

---

<nav class="lf-step-nav" markdown>
[← 1. Escenario, efectivo, brókers y posiciones](scenario.md){ .lf-step-nav__prev }
[3. Estrategia y cálculo →](strategy.md){ .lf-step-nav__next }
</nav>
