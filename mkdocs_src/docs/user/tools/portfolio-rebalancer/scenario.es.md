# 🎬 1. Escenario, efectivo, brókers y posiciones

Los cuatro primeros pasos del [Reequilibrador de cartera](index.md): qué planificas, con qué efectivo, en qué brókers y a partir de qué posiciones.

## 🎬 Escenario

Reequilibras una cartera que ya tienes: el cálculo parte de las posiciones y el efectivo que aportas al plan, lo cuenta todo y mueve el conjunto lo más cerca posible de los pesos objetivo.

La **Divisa de valoración** y la fecha de referencia funcionan como en el PAC: los importes se comparan y se resumen en la divisa de valoración, el dinero permanece en su propia divisa y la fecha es siempre hoy.

## 💰 Liquidez

Las tres fuentes son las mismas que en el PAC: **De tus brókers** (efectivo que ya está en tus brókers, con cuánto de él usar), **Nueva aportación** y **Cuenta externa**. Solo cuenta lo que eliges aquí: el efectivo que un bróker mantiene por encima del importe a usar queda fuera del plan.

Lo que cambia es adónde puede ir el dinero. No hay rutas de financiación que configurar: cada fuente de efectivo y cada aportación pueden llegar a cualquier bróker del plan, y el cálculo decide cuánto se mueve adónde.

- Una **aportación** puede depositarse, en su propia divisa, en cualquier bróker donde el plan pueda comprar.
- El efectivo que ya está en un bróker, o en una cuenta externa, puede **transferirse** a otro bróker del plan, en la divisa que ya tiene.

Las transferencias entre brókers se consideran **gratuitas e inmediatas**: el plan no aplica ninguna comisión ni demora por ellas. Entre planes igual de buenos, prefiere el que tiene menos operaciones, por lo que no mueve dinero sin motivo. Dos reglas mantienen el plan ejecutable paso a paso: el dinero viaja entre brókers solo en la divisa que ya tiene, y un efectivo al que se le aplica una conversión de divisa no envía nada a otro bróker. Un bróker inactivo conserva lo que tiene, pero no mueve nada.

## 🏦 Brókers

Añadir y configurar un bróker funciona como en el PAC: **Elegir bróker existente** o **Bróker manual**, el modo de orden, el **Incremento**, la **Comisión de compra**, la **Conversión de divisa** y **Guardar en el bróker**. Consulta [Brókers](../pac-allocator/scenario.md#brokers) en el asignador PAC para las fórmulas del incremento y de la comisión.

Aquí no hay ningún ajuste de **Liquidez utilizable**, porque todas las fuentes de efectivo pueden llegar a cualquier bróker. Pueden aparecer dos tipos más de tarjeta debajo de los brókers del plan:

- **solo liquidez**: una cuenta cuyo efectivo cuenta en la cartera, pero en la que no se coloca ninguna orden, como una cuenta externa. El plan puede mover su efectivo a los brókers donde compra. La editas en el paso **Liquidez**.
- **solo posiciones**: un bróker donde tienes algunas de las posiciones del escenario, pero que no está entre los brókers del plan. Sus posiciones cuentan en la cartera, pero el plan no compra nada allí ni usa su efectivo. **Añadir al plan** lee ese bróker desde LibreFolio y lo añade como cualquier bróker copiado, de modo que el plan también puede operar allí.

## 💼 Activos y posiciones {: #assets-and-positions }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="rebalancer-step-assets" alt="El paso Activos del Reequilibrador: un activo con su precio y su composición y, debajo, la tabla Posiciones, con la cantidad y el precio medio de compra de cada posición y, en una pantalla ancha, su valor y su plusvalía latente; una flecha ámbar señala la cantidad cambiada a mano y un icono de copia la copiada">
</div>

Añade activos como en el PAC: busca los activos registrados en LibreFolio, añade **Tus activos** o añade un **Activo manual**. Los precios (**Automático** o **Manual**) y las composiciones funcionan de la misma manera.

Lo que cambia es que un activo de LibreFolio viene con **tus posiciones**:

- **Tus activos** copia, para cada activo que eliges, lo que tienes de él bróker por bróker. Un activo que ya está en el escenario sigue siendo seleccionable: añadirlo de nuevo actualiza sus posiciones con los datos más recientes y conserva cualquier cantidad que hayas cambiado.
- Un activo encontrado con la búsqueda también trae tus posiciones, si lo tienes.

Debajo de cada activo, una tabla **Posiciones** las lista:

- **Bróker**: dónde tienes la posición. En una cuenta compartida, una insignia junto al nombre muestra tu parte de ella.
- **Cantidad**: las unidades desde las que parte el plan, es decir, tu parte de lo que mantiene el bróker; un icono en el campo indica que se copió de LibreFolio. Cámbiala para simular una cartera diferente: el icono se convierte en una flecha ámbar que recupera el valor copiado, y LibreFolio no se modifica. Una cantidad debe ser un número a partir de $0$.
- **Precio medio de compra**: lo que te costó de media cada unidad, en la divisa de valoración, indicada en el título de la columna. «Auto» es el dato de LibreFolio; si escribes el tuyo, pasa a «Manual». Un coste registrado en otra divisa deja el campo vacío.
- **Valor**: cantidad × precio, en la divisa del precio.
- **Plusvalía latente**: lo que ganarías vendiendo hoy, antes de comisiones e impuestos: valor menos precio de compra, en la divisa de valoración. Cuando no se puede calcular, pasa el puntero sobre «—» para ver el motivo.
- **En custodia**: las unidades que el bróker mantiene en la cuenta, junto con tu parte de la cuenta cuando es compartida.

En una pantalla estrecha la tabla conserva **Bróker**, **Cantidad** y **Precio medio de compra**. Con **Invertir y vender**, una línea bajo la tabla pide el precio medio de compra que le falta a una posición que el plan puede vender.

!!! example "Valor y plusvalía latente"

    Tienes 10 unidades que te costaron 80,00 € cada una y el precio es 100,00 €. **Valor** muestra 1.000,00 € y **Plusvalía latente** +200,00 €.

Las posiciones proceden solo de LibreFolio: no puedes añadir una a mano. Un activo manual, o un activo que no tienes, parte de cero. Cada posición se valora al precio de su activo, por lo que una posición cuyo activo no tiene precio hace que el cálculo lo solicite.

---

<nav class="lf-step-nav" markdown>
[← Reequilibrador de cartera](index.md){ .lf-step-nav__prev }
[2. Rutas y objetivos →](routing-targets.md){ .lf-step-nav__next }
</nav>
