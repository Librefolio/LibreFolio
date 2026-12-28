# 🥧 Panel de asignación {: #allocation-panel }

¿De qué se compone la cartera y cómo ha cambiado? El panel **Asignación de activos** la reparte por **Tipo**,
**Sector**, **Área** o **Activo**, el último día del rango (**Ahora**) o a lo largo del tiempo (**Historial**). En una tarjeta estrecha
las cuatro pestañas conservan solo sus iconos, igual que en la [pestaña de Asignación](../allocation.md#dimensions-and-views): detente en
una, o púlsala largo rato, para ver su nombre.

<div class="lf-screenshot-carousel" data-carousel="carousel-alloc" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active alloc-crop-container" data-title="Tipo (Actual)" alt="Asignación por tipo — actual">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-type-now" alt="Asignación por tipo — actual">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Sector (Actual)" alt="Asignación por sector — actual">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-sector-now" alt="Asignación por sector — actual">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Área (Actual)" alt="Asignación por geografía — actual">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-geo-now" alt="Asignación por geografía — actual">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Tipo (Histórico)" alt="Historial de asignación por tipo">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-type-history" alt="Historial de asignación por tipo">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Sector (Histórico)" alt="Historial de asignación por sector">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-sector-history" alt="Historial de asignación por sector">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Área (Histórico)" alt="Historial de asignación por geografía">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-geo-history" alt="Historial de asignación por geografía">
  </div>
</div>

## 🗂️ Cuatro dimensiones

| Dimensión | Qué muestra |
|-----|--------------|
| **Tipo** | Qué es cada posición —su [tipo de activo](../../../financial-theory/instruments/asset-types/index.md), como Acción, ETF, Bono, Fondo o Cripto— más **Liquidez** para tu efectivo. Los subtipos cuentan con su [familia](../../../financial-theory/instruments/asset-types/index.md#families-and-subtypes), como un **ETF de renta variable** junto con tus demás ETF. |
| **Sector** | Sector industrial: 💻 Tecnología, 🏦 Finanzas, 💊 Salud, etc. |
| **Área** | Dónde están invertidos tus activos, país por país, según la distribución geográfica de cada activo |
| **Activo** | Cuánto pesa cada activo individual: una porción por activo, con **Liquidez** para tu efectivo. Consulta [Activo](#allocation-by-asset). |

## 🕰️ Ahora e historial

- **Ahora** es el reparto el último día del rango. Pasa el cursor sobre una porción o un país para ver su porcentaje
  e importe; en el caso del tipo, la información emergente también muestra el tipo de activo como insignia (Liquidez, tu
  efectivo, no tiene ninguna), y el donut puede tener [dos anillos](#allocation-type-rings).
- **Historial** muestra cómo cambió el reparto, útil para ver el rebalanceo. Por tipo, cada familia es un área; al pasar el cursor
  sobre una fecha se listan sus subtipos, como *ETF genérico* y *ETF de renta variable*.

**Sin dato**, la parte sin sector o país registrado, aparece **rayada** en el donut y en **Historial**
([Sin clasificar](../allocation.md#filters-outside)). En el mapa de **Área**, los países rayados son aquellos donde no
tienes nada.

El panel recuerda la vista y la pestaña en este navegador, para cada usuario, y las comparte con las páginas de bróker.

Para examinar solo una parte de tu cartera, con filtros, una tabla y una matriz de clase por dimensión, haz clic en la insignia
**Analizar**: abre la [pestaña de Asignación](../allocation.md).

## 🧩 Activo {: #allocation-by-asset }

¿Qué activos individuales pesan más? **Activo** divide la cartera activo por activo en lugar de por categoría.

- **Ahora** — un gráfico circular con el peso de cada activo el último día del rango seleccionado. Cada porción muestra el icono de su activo —el propio o el de su tipo cuando no tiene ninguno o no se puede cargar; el efectivo muestra el de Liquidez. No hay leyenda: pasa el cursor sobre una porción para leer el tipo de activo, como insignia, y luego el nombre, la parte y el importe.
- **Historial** — cómo cambió con el tiempo la distribución por activo. **Se incluyen las posiciones cerradas**, así que un activo que vendiste sigue apareciendo en los días en que lo tenías.
- **Los colores** siguen el peso actual: el activo más pesado recibe el primer color, luego los demás por peso y después los activos cerrados, empezando por el cerrado más recientemente. El gráfico circular, el historial y las líneas de [Rentabilidad de las posiciones](../positions/return-chart.md) usan el mismo color para el mismo activo.

## 🍩 Dos anillos por tipo {: #allocation-type-rings }

En cuanto tienes un activo con subtipo, como un **ETF de renta variable** o **Crowdfunding inmobiliario**, el donut **Ahora** de **Tipo** dibuja dos anillos:

- **Anillo interior** — una porción por familia, con su icono donde cabe: todos tus ETF (el **ETF** genérico y todos los subtipos) juntos, **Crowdfund** con **Crowdfunding inmobiliario**, y cada uno de los demás tipos, **Liquidez** incluido, por separado. Estas son las familias que agrupa el [menú de Tipo](../../assets/create-edit/index.md#choosing-the-asset-type) del activo.
- **Anillo exterior** — más fino y separado, divide cada familia que tiene subtipos en sus miembros, en tonos del color de la familia, con una etiqueta donde hay espacio. El miembro genérico se lee *ETF genérico* o *Crowdfund genérico*.
- **Pasa el cursor** sobre una porción para ver su parte e importe; en el anillo exterior, una última línea que empieza por **↳** da la parte de toda la familia.
- **La leyenda** solo lista familias: al hacer clic en una se ocultan sus porciones en ambos anillos.

Sin ningún subtipo, el donut mantiene un solo anillo.

## 💵 El efectivo como Liquidez

Tu efectivo es la porción **Liquidez** de **Tipo**, **Sector** y **Activo**; el mapa de **Área** lo deja fuera, ya que el efectivo no pertenece a ningún país. Con el filtro de bróker activado, el panel muestra solo los activos y el efectivo de los brókeres seleccionados.

## ➖ Efectivo negativo {: #allocation-negative-cash }

El porcentaje de cada porción es su importe dividido por la suma de todas las porciones, incluido el efectivo, así que el efectivo negativo altera las partes:

- **Efectivo por debajo de cero, activos por encima** — por ejemplo, 1.500 € en acciones con un efectivo de −500 € en un descubierto: las porciones suman 1.000 €, así que **Liquidez** marca −50% y las acciones 150%. Los porcentajes siguen sumando 100%.
- **Nada que repartir** — cuando las porciones suman cero o menos, ninguna porción tiene porcentaje: 500 € en acciones compradas con un descubierto de −500 €, o una cartera que vaciaste, cuya única porción es **Liquidez** a cero. Cada porción muestra `—` en lugar de un porcentaje y conserva su importe, y el gráfico no tiene nada que dibujar y lo indica. En **Historial**, un día en el que las porciones suman cero o menos tampoco tiene porcentajes.
- **Un resto minúsculo** de 0,00001 unidades o menos, que puede dejar una venta de casi todas las unidades, no es una posición: no tiene porción.

---

## 🔗 Relacionado

- 💰 **[Tarjetas de KPI](../kpi-cards.md)** — Patrimonio neto, P&L período, Rentabilidades
- 💼 **[NAV / Patrimonio neto](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- 💸 **[Capital depositado y P&L total](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- 📈 **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** · **[MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** · **[Efecto timing](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)**
- 🛠️ **[Funcionamiento interno de los gráficos](../../../developer/frontend/components/charts/index.md)** — para desarrolladores: cómo se construyen estos gráficos

---

*[⬅️ Volver al resumen del panel](../index.md)*
