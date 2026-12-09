# 🎬 Escenario, liquidez, brókeres y activos

## 🎬 Escenario

Planificas una nueva inversión, un «PAC puro»: el cálculo parte de una cartera vacía, por lo que no se cuenta lo que ya tienes, y reparte el efectivo que elijas entre los Activos, lo más cerca posible de los pesos objetivo.

Aquí estableces la **Divisa de valoración**, en la que se comparan y resumen los importes. Al principio es la **Divisa predeterminada** de tus preferencias. El dinero permanece en su propia moneda: cada cambio necesario aparece en el plan.

La fecha de referencia es siempre hoy: el planificador la vuelve a establecer antes de cada copia desde LibreFolio y antes de cada cálculo.

## 💰 Liquidez

¿De dónde viene el dinero? Puedes combinar varias fuentes:

- **De tus brókeres**: efectivo que ya está en tus brókeres en LibreFolio. Eliges cuánto de él usar.
- **Nueva aportación**: dinero nuevo que añades, como la cuota del PAC.
- **Cuenta externa**: un saldo en una cuenta no registrada en LibreFolio, por ejemplo en tu banco. Declaras cuánto hay y cuánto usar. Desde una cuenta externa no se compra nada: su dinero se envía a un bróker.

El bróker que recibe una aportación o el dinero de una cuenta externa se elige en el paso **Brókeres**. Cada importe permanece en su propia moneda.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-liquidity" alt="El paso Liquidez, junto a la lista de pasos: efectivo de un bróker, con el importe a usar de lo disponible; una nueva aportación, con su importe y moneda; y una cuenta externa, con su liquidez declarada y el importe a usar">
</div>

## 🏦 Brókeres {: #brokers }
Añade los brókeres donde el plan puede comprar: **Elegir bróker existente** copia uno de los tuyos, y **Bróker manual** añade uno a mano. En cualquier caso, son datos del escenario: el bróker en sí nunca se modifica. Las comisiones y los modos de orden no se registran en LibreFolio, por eso los estableces aquí.

Para cada moneda en la que compres, establece:

- El modo de orden: **Por número de títulos** o **Por importe**.
- El **Incremento** $\Delta$: cada orden propuesta es un múltiplo entero de él. Con $q$ el tamaño de una orden, en unidades o como importe:

    $$
    q = k\,\Delta, \qquad k = 0, 1, 2, \dots
    $$

    Por número de unidades, $\Delta$ es un número entero: $\Delta = 1$ significa solo unidades enteras. Por importe, $\Delta$ es el importe más pequeño que puedes introducir, como $\Delta = 0.01$, y las unidades que obtienes pueden ser fracciones de una unidad.

- La **Comisión de compra**: una **Parte fija** $f$ más un **Porcentaje** $r$ del importe de la orden $A$, con el margen sobre el precio incluido. El **Mínimo** $f_{\min}$ y el **Máximo** $f_{\max}$ limitan solo la parte porcentual, y un **Máximo** vacío no establece límite superior:

    $$
    \text{comisión} = f + \min\big(\max(r\,A,\ f_{\min}),\ f_{\max}\big)
    $$

    La comisión se cobra en cada orden, y sin orden no hay comisión. Se paga con tu liquidez y no se invierte. Por ejemplo, con $r = 0.19\%$, $f_{\min} = 1.50$, $f_{\max} = 18$ y sin parte fija, una orden de $500$ paga $1.50$, una de $2.000$ paga $3.80$, y una de $20.000$ paga $18$.

Cada bróker también tiene dos ajustes propios:

- **Liquidez utilizable**: el dinero que el plan puede usar para comprar allí, es decir, el efectivo propio del bróker más las aportaciones y otras cuentas que permitas. Al principio se permiten todas: puedes excluir una fuente, limitar cuánto de ella se usa allí y darle una **Prioridad** ($0$ = preferida).
- **Conversión de divisa**: **Conviertes tú antes de comprar** o **El bróker convierte al comprar**. Ambos convierten al tipo del paso **Cambio** menos el spread, así que el cálculo es el mismo en ambos casos: solo cambia la forma en que el plan muestra la conversión.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-brokers" alt="El editor de bróker, como datos de escenario que dejan el bróker sin cambios: bajo Cómo compras, moneda por moneda, el Tipo de orden Por importe, el Incremento y la Comisión de compra con su mínimo, porcentaje, máximo y parte fija; Conversión de divisa con El bróker convierte cuando compras seleccionado; y Aplicar al borrador">
</div>

Aún no soportado: un régimen fiscal, pérdidas y comisiones de venta para un bróker.

## 💼 Activos

Añade los Activos que el plan puede comprar, en cualquier combinación:

- busca los Activos registrados en LibreFolio;
- añade **Tus Activos**: aquellos con una posición abierta hoy en tus brókeres, añadidos solo como filas, sin cantidades;
- añade un **Activo manual**.

Cada precio es uno de estos:

- **Auto**: el último precio almacenado en LibreFolio, leído de nuevo justo antes del cálculo. No se llama a ningún proveedor de datos.
- **Manual**: tu propio precio, usado tal como se introduce y nunca se vuelve a leer.

Un precio faltante permanece en el borrador: el cálculo lo solicita.

La composición por país, sector y tipo, copiada del Activo o introducida a mano, alimenta solo los mapas y barras de exposición del resultado, no el cálculo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-assets" alt="El paso Activos: Buscar Activo, Tus Activos y Activo manual, luego un Activo de LibreFolio con precio Auto, otro con precio Manual, y un Activo manual con su insignia Manual, cada uno con su precio y composición">
</div>
