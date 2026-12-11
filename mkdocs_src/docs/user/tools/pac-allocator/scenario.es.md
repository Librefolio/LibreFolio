# 🎬 1. Escenario, efectivo, brókeres y activos

Los cuatro primeros pasos del planificador indican qué dinero tienes, dónde puedes comprar y qué.

## 🎬 Escenario

Establece la **Divisa de valoración**: la moneda en la que se comparan y suman los importes. Inicialmente es la
**Divisa predeterminada** de tus preferencias.

- El dinero permanece en su propia moneda: cada cambio de divisas que necesita el plan aparece en el plan.
- La fecha de referencia es siempre hoy. El planificador la vuelve a establecer antes de cada copia desde LibreFolio y antes de cada
  cálculo.

## 💰 Efectivo

Elige de dónde viene el dinero. Puedes combinar varias fuentes:

- **De tus brókeres**: efectivo que ya está en tus brókeres en LibreFolio. Tú eliges cuánto usar.
- **Nueva aportación**: dinero nuevo que añades, como la cuota del PAC.
- **Cuenta externa**: un saldo en una cuenta no registrada en LibreFolio, por ejemplo en tu banco. Declaras
  cuánto hay y cuánto usar.

No se compra nada desde una cuenta externa ni desde una aportación: su dinero va a un bróker, que eliges en el paso
**Brókeres**. Cada importe permanece en su propia moneda.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-liquidity" alt="El paso Efectivo, junto a la lista de pasos: efectivo de un bróker, con el importe a usar de lo disponible; una nueva aportación, con su importe y moneda; y una cuenta externa, con su efectivo declarado y el importe a usar">
</div>

## 🏦 Brókeres {: #brokers }
Añade los brókeres donde el plan puede comprar:

- **Elegir bróker existente** copia uno de los tuyos, con los modos de orden, las comisiones y la conversión de divisa registrados para él.
  **Restaurar los valores copiados** devuelve lo que se copió.
- **Bróker manual** añade uno a mano.

En cualquier caso, el bróker es un dato del escenario: editarlo aquí no modifica tu bróker.

### 🛒 Cómo compras, moneda a moneda

- **Tipo de orden**: **Por número de títulos** o **Por importe**.
- **Incremento** $\Delta$: cada orden es un múltiplo entero de él, $q = k\,\Delta$ con $k = 0, 1, 2, \dots$ Por
  número de unidades, $\Delta = 1$ significa solo unidades enteras. Por importe, $\Delta$ es el importe más pequeño que puedes introducir,
  como $0.01$, y las unidades que obtienes pueden ser fraccionarias.
- **Comisión de compra**: una **Parte fija** $f$ más un **Porcentaje** $r$ del importe de la orden $A$, margen sobre el precio incluido.
  El **Mínimo** $f_{\min}$ y el **Máximo** $f_{\max}$ limitan solo la parte porcentual; un **Máximo** vacío
  no establece ningún límite.

$$
\text{fee} = f + \min\big(\max(r\,A,\ f_{\min}),\ f_{\max}\big)
$$

La comisión se paga con tu efectivo, en cada orden; sin orden, no hay comisión.

!!! example "Una comisión con un mínimo y un máximo"

    Con $r = 0.19\%$, $f_{\min} = 1.50$, $f_{\max} = 18$ y sin parte fija: una orden de 500 paga 1,50, una de
    2000 paga 3,80, una de 20 000 paga 18.

### 💶 Efectivo y conversión

- **Liquidez utilizable**: el dinero que el plan puede usar para comprar ahí. Al principio es el efectivo propio del bróker más cada
  aportación y cuenta externa. Puedes excluir una fuente, ponerle un tope y darle una **Prioridad** ($0$ =
  preferente).
- **Conversión de divisa**: **Conviertes tú antes de comprar** o **El bróker convierte cuando compras**. Ambas usan el tipo
  de cambio del paso **Cambio** menos el spread de conversión, así que las cifras del plan son las mismas: solo cambia la forma en que el plan muestra la conversión.

### 💾 Guardar en tu bróker

En un bróker copiado, **Guardar en el bróker** guarda de nuevo en tu bróker en LibreFolio el modo de orden, el
**Incremento**, la **Comisión de compra** y la **conversión de divisa** de las monedas del escenario.

1. Haz clic en **Guardar en el bróker**: el planificador enumera lo que cambiaría, moneda a moneda.
2. Haz clic en **Confirmar** para escribirlo.

Las demás monedas del bróker y su régimen fiscal se mantienen como están. Una comisión de venta configurada para ser la misma que la comisión de compra
se actualiza con la nueva comisión de compra.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-brokers" alt="El editor de bróker, como datos del escenario que dejan el bróker sin cambios: en Cómo compras, moneda a moneda, el Tipo de orden Por importe, el Incremento y la Comisión de compra con su mínimo, porcentaje, máximo y parte fija; Conversión de divisa con la opción El bróker convierte cuando compras seleccionada; Guardar en el bróker y Aplicar al borrador">
</div>

??? info "No compatible: régimen fiscal, pérdidas y comisiones de venta"

    El régimen fiscal, las pérdidas y las comisiones de venta de un bróker se refieren a las ventas, y el PAC solo compra.

## 💼 Activos

Añade los activos que el plan puede comprar, en cualquier combinación:

- busca los activos registrados en LibreFolio;
- **Tus activos**: los que tienen una posición abierta hoy en tus brókeres, añadidos solo como filas, sin cantidades;
- **Activo manual**: uno que describes a mano.

Cada precio es uno de estos dos:

- **Auto**: el último precio almacenado en LibreFolio, leído de nuevo justo antes del cálculo. No se llama a ningún proveedor de datos.
- **Manual**: tu propio precio, usado tal como lo introduces.

Un precio que falta permanece en el borrador: el cálculo lo solicita. La composición por país, sector y tipo, copiada
o introducida, solo alimenta los gráficos de exposición del resultado, nunca el cálculo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-assets" alt="El paso Activos: Buscar activo, Tus activos y Activo manual, luego un activo de LibreFolio con precio Auto, otro con precio Manual y un activo manual con su insignia Manual, cada uno con su precio y composición">
</div>

---

<nav class="lf-step-nav" markdown>
[← Asignador PAC](index.md){ .lf-step-nav__prev }
[2. Rutas y objetivos →](routing-targets.md){ .lf-step-nav__next }
</nav>
