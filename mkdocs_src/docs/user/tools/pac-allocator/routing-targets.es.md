# 🔀 2. Rutas y objetivos

Estos dos pasos indican qué bróker puede comprar qué activo y cómo debe repartirse el dinero entre los activos.

## 🔀 Rutas {: #routing }
1. Para cada bróker, elige qué activos puede comprar: **Permitir todo**, **Excluir todo** o haz clic en cada uno.
2. Solo donde los necesites, establece límites en una ruta. Se miden como las órdenes de ese bróker, en unidades o como un
   importe. Los campos vacíos no restringen nada.

| Ajuste | Qué hace |
|---|---|
| **Compra mínima** $q_{\min}$ | Si el plan compra ahí, compra al menos esta cantidad: $q = 0$ o $q \ge q_{\min}$ |
| **Compra máxima** $q_{\max}$ | Lo máximo que el plan puede comprar ahí: $q \le q_{\max}$ |
| **Prioridad** | Solo sirve para desempatar ($0$ = preferido), entre planes igual de buenos y con el mismo número de operaciones |
| **Margen sobre el precio** $m$ | Cada compra se contabiliza a $p\,(1 + m)$ en lugar del precio unitario $p$, para cubrir una subida de precio antes de la orden |

Una ruta nunca obliga a comprar. Para que el plan compre al menos un valor concreto de un activo, asigna al activo un mínimo
en el paso **Objetivos**.

El margen sobre el precio es una reserva, no se invierte, y el plan lo cuenta como un coste: la parte **Coste del margen** de **Costes
y comisiones**.

!!! example "Un margen sobre el precio del 0,5 %"

    Un activo con un precio de 100,00 se contabiliza a 100,50. Por importe, una orden de 1.005,00 compra 10 unidades y 5,00 quedan
    apartados como margen.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-routing" alt="El paso Rutas: para cada bróker, su configuración de órdenes, Permitir todo, Excluir todo y cuántos activos puede comprar; en el primer bróker, activos excluidos y uno permitido con su Compra mínima, Compra máxima, Margen sobre el precio y Prioridad">
</div>

## ⚖️ Objetivos

Reparte el dinero que el plan puede invertir, la **Base de los objetivos**, entre los activos y las posibles
[filas de liquidez con un objetivo](#cash-as-a-target): un objetivo $w_i$ por fila en la columna **Objetivo %**, se permiten decimales. Para
calcular, los objetivos deben sumar exactamente el 100 %.

Tres acciones te ayudan a conseguirlo:

- **Equilibrar todo** reescala cada objetivo y mantiene sus proporciones. Si todos son 0, cada fila recibe una parte igual.
  El redondeo mantiene el total exactamente en el 100 %.
- **Equilibrar al 100 %**, en una fila, da a esa fila lo que falta o le quita el exceso. **Equilibrar las
  filas seleccionadas al 100 %** reescala solo las filas que marques.
- **Copiar la distribución actual** asigna a cada activo su peso actual en los brókers que marques, contando solo estos
  activos y no el efectivo. Un activo que introdujiste a mano obtiene 0.

!!! example "Equilibrar todo"

    Unos objetivos del 30 %, 30 % y 20 % suman el 80 %. **Equilibrar todo** los convierte en 37,5 %, 37,5 % y 25 %.

**Copiar la distribución actual** solo asigna pesos, una base para editar y no un consejo. Un objetivo que hayas cambiado no
se sobrescribe sin tu confirmación. Un activo sin ningún precio pesa lo que te costó.
Una fila de liquidez conserva su propio objetivo: si el total supera el 100 %, vuelve a equilibrar.

### 📏 Límites

La columna **Límites** contiene un **min** y un **max** del valor de cada activo al final del plan:

- un importe en la divisa de valoración, como `500`;
- o un porcentaje del dinero que el plan puede invertir, como `35%`;
- un campo vacío no establece ningún límite.

A diferencia de un objetivo, un límite es una restricción estricta: el plan nunca termina por debajo de un mínimo ni por encima de un máximo.

### 💶 La liquidez como objetivo {: #cash-as-a-target }

**Añadir liquidez** convierte la liquidez de un bróker en una moneda en una fila, como un activo. Dale un objetivo para mantener ahí una
parte del dinero, un min o un max, o ambos. Sin objetivo, la fila solo tiene sus límites y no cuenta para el 100 %.

El objetivo es una parte del dinero del plan, no de tu patrimonio. Para mantener en liquidez el 10 % de tu **patrimonio**, usa el
[Reequilibrador de cartera](../portfolio-rebalancer/index.md).

!!! example "Mantener una parte en liquidez"

    Inviertes 1.000,00 EUR con objetivos del 60 % en el ETF A, del 30 % en el ETF B y del 10 % en la liquidez en EUR de un bróker. Con
    precios que dividen exactamente y sin costes, el plan compra 600,00 de A y 300,00 de B, y deja 100,00 en esa liquidez.

Una **Cuenta externa** solo sirve para pagar a los brókers: no recibe aportaciones. Para mantener parte de una aportación en la liquidez de
esa cuenta, añádela como **Bróker manual**.

Un objetivo sobre una liquidez detiene el cálculo en dos casos, y el mensaje nombra la liquidez:

- el dinero que ya está en esa liquidez no tiene ninguna ruta hacia una compra: desmárcalo en el paso Liquidez, añade una ruta o quita el
  objetivo;
- ningún dinero elegido puede entrar en esa liquidez: elige el dinero que ya hay allí, añade una ruta que llegue a ella o quita el objetivo.

### 🔍 Comprobar los límites

La fila **Total** suma los objetivos, los mínimos y los máximos. Debajo de la tabla, **Revisa los límites** enumera
los problemas a medida que escribes.

- Estos detienen el cálculo: un límite que no es un importe ni un porcentaje, un porcentaje superior al 100 %, un mínimo
  superior a su máximo, mínimos en porcentaje que suman más del 100 %.
- Estos solo advierten: un mínimo, o todos los mínimos juntos, por encima del dinero que el plan puede invertir.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-targets" alt="El paso Objetivos del asignador PAC: la nota sobre qué escribir en la columna Límites; para cada activo, su barra de distribución, su porcentaje objetivo y sus campos min y max; la fila Total al 100 %; Equilibrar todo, desactivado porque los objetivos ya están equilibrados, Copiar la distribución actual y Añadir liquidez">
</div>

??? info "Redondeo y una banda de efectivo estrecha"

    El redondeo al céntimo puede llevar una entrada de efectivo con una banda muy estrecha ligeramente por encima de su límite. Una nota en el resultado indica entonces cuánto se ha superado.

??? info "Cuando no se ofrece Equilibrar"

    **Equilibrar al 100 %** no se ofrece cuando el total ya es el 100 %. Está desactivado, con su motivo, cuando un objetivo no es un número o cuando las filas que no marcaste ya suman el 100 % o más.

---

<nav class="lf-step-nav" markdown>
[← 1. Escenario, efectivo, brókers y activos](scenario.md){ .lf-step-nav__prev }
[3. Cambio (solo cuando sea necesario) →](fx.md){ .lf-step-nav__next }
</nav>
