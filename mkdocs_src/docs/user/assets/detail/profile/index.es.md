# 👤 Perfil

La pestaña **Perfil** de la página del activo, entre **Resumen** y **Riesgo y escenarios**, te dice *qué es el activo*:
dónde invierte, cuánto cuesta, qué paga y quién lo emite. Esta página explica de dónde proceden esos datos —los
**enriquecedores** del activo—, cuándo se leen y cómo corregirlos o consultar su historial.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-classification" alt="La pestaña Perfil de un activo: su distribución sectorial y geográfica" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧾 Qué contiene el perfil {: #what-the-profile-holds }

El perfil son los datos descriptivos del activo, a diferencia de sus precios:

- **Clasificación** — la **Distribución sectorial** y la **Distribución geográfica** (véase
  [Clasificación](../classification.md)).
- **Descripción** — un texto breve sobre el activo.
- **Cifras clave** — el **Coste anual (TER)**, la **Retención extranjera**, el **Tamaño del fondo**, la
  **Capitalización bursátil**, la **Rentabilidad bruta**, la **Duración modificada**, el **Cupón anual** y el
  **Vencimiento**.
- **Detalles**, por grupo:
    - **El fondo** — gestora, índice replicado, replicación, política de distribución (acumulación o
      distribución), domicilio, divisa del fondo, fecha de lanzamiento, comisión de gestión;
    - **La empresa** — sector, industria, país del emisor, sitio web, y los ingresos y el beneficio neto del último
      ejercicio fiscal, con ese año al lado (por ejemplo *78.057.000.000 € (ejercicio 2025)*);
    - **La moneda** — fecha de lanzamiento (el día del primer bloque), sitio web, categorías; solo en una
      criptomoneda (la nota de abajo);
    - **Identidad** — forma jurídica y tipo de emisor, junto al ISIN del activo, el ticker y otros identificadores (los libres, sin tipo, son una fila de chips);
    - **El bono** — cupón por periodo, frecuencia y tipo de cupón, base de cómputo de días, rentabilidad neta, cupón corrido, emisor,
      lote mínimo, fecha de devengo, prima de fidelidad, calendario de cupones, condiciones de reembolso.

!!! info "🪙 La moneda"

    Una criptomoneda muestra **La moneda** e **Identidad**; **El fondo**, **La empresa** y **El bono** no se aplican a ella y
    aparecen ahí solo si contienen un valor guardado. En cualquier otro activo es al contrario: **La moneda** no se muestra,
    salvo que ya haya un valor suyo guardado en ese activo, y ese valor permanece visible.

Cada elemento tiene su propio **icono**, el mismo en cualquier lugar donde se mencione: las tarjetas, los detalles, la ventana **Datos del
perfil**, los últimos cambios y el historial.

Cada elemento tiene un **historial**. Un valor se mantiene desde un día determinado hasta que otro lo sustituye, y LibreFolio
recuerda quién lo dio: una fuente, o una persona que lo escribió a mano. Un valor nuevo se guarda solo cuando difiere del
actual, así que el historial muestra cambios reales, no todas las lecturas.

El perfil también alimenta otras partes de LibreFolio: los gráficos de asignación del panel, la
pestaña **Riesgo y escenarios** ([Página de detalle del activo](../index.md)) (la duración modificada de un bono, por
ejemplo) y la exportación IA.

---

## 🗂️ La pestaña Perfil {: #profile-tab }

De arriba abajo:

1. **[Clasificación](../classification.md)** — la distribución sectorial y geográfica.
2. **Descripción**.
3. **Datos** — una tarjeta por cifra clave. El coste anual, el tamaño del fondo, la capitalización bursátil, el rendimiento bruto, la duración modificada
   y el cupón anual también dibujan un pequeño gráfico de sus valores a lo largo del periodo.
4. **Detalles** — los grupos enumerados [arriba](#what-the-profile-holds).
5. **[Cupones](#coupons)**, solo en un bono: cuándo paga, y cuánto.
6. **Últimos cambios** — un panel, cerrado al principio ([abajo](changes.md#latest-changes)).
7. **Enriquecedores del activo** — los enriquecedores del activo en su orden, cada uno con un enlace a su página en la fuente, para comprobar un valor
   contra la fuente a simple vista. No se muestra cuando el activo no tiene ningún enriquecedor.

Conviene saber:

- Los valores **siguen el periodo** elegido en la parte superior de la página: la pestaña muestra el valor que cada elemento tenía al final de
  dicho periodo, y los gráficos de las tarjetas lo abarcan. Un elemento sin valor en el periodo indica *no disponible*.
- El tamaño del fondo, la capitalización bursátil, los rendimientos, la duración y el cupón corrido cambian en cada lectura. Cuando una fuente no ha
  confirmado alguno de ellos durante más de 30 días, se muestra *Confirmado el …, no actualizado* bajo el valor.
- Un **punto** en la pestaña **Perfil** significa que el activo no tiene enriquecedor: nada mantiene su perfil actualizado.

## 🎟️ Los cupones de un bono {: #coupons }

En un activo de tipo **Bono**, la tarjeta **Cupones** dice cuándo paga el bono y cuánto por 100 de nominal, desde el
inicio del periodo de la página hasta el vencimiento.

<div class="lf-screenshot-carousel" data-carousel="carousel-profile-coupons" data-carousel-interval="6000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="detail-profile-coupons" data-title="Cupón fijo" alt="La tarjeta Cupones de un bono a tipo fijo: el próximo cupón con su día y su importe por 100, el devengo, el vencimiento, la frecuencia, el tipo y el cómputo de días, el gráfico con los carriles Tipo y Cupones, y la tabla de los días de pago, cada uno a 2,00 por 100">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="detail-profile-coupons-floating" data-title="Cupón variable" alt="La tarjeta Cupones de un bono a tipo variable: el próximo cupón a 1,90 por 100, los siguientes por fijar, y la prima de fidelidad de 0,80 en el último día de pago">
</div>

Haz clic en un cupón del gráfico para encontrar su fila en la tabla, o en una fila para encontrar su cupón en el gráfico.

!!! example "Qué significa 2,00 por 100"

    Quien tiene 1.000 de nominal recibe 20,00 en cada pago, antes de impuestos.

Conviene saber:

- Un cupón *pagado* es aquel cuyo día de pago ha pasado. Si el dinero te ha llegado **a ti** lo dice el Panel, en el
  [Calendario de cupones](../../../dashboard/coupon-calendar.md) de los bonos que tienes.
- *Por fijar* significa que la fecha se conoce y el importe todavía no, como en los cupones más lejanos de un bono a tipo
  variable.
- La tarjeta lee el perfil **de hoy**, sea cual sea el periodo. El periodo solo decide desde qué día empieza la tabla, y
  desde qué día se cuentan *próximo* y los días.

### 🧩 Los datos que necesita el calendario {: #coupons-missing }

Cuando falta algo, la tarjeta lo nombra, con un botón **Editar los datos** al lado para [escribirlo a
mano](changes.md#edit-data). Para un bono cotizado, un [enriquecedor](enrichers.md) puede rellenarlo por ti.

| Dato | Qué aporta |
|------|------------|
| **Vencimiento** y **Frecuencia del cupón** | Los días de pago. Sin ellos no hay calendario. A un bono **Cupón cero** le basta el vencimiento. |
| **Fecha de devengo** | Los cupones ya pagados. Sin ella, aparecen desde el primer precio guardado; si no hay un precio anterior, desde hoy, o desde el final del periodo si llega antes. Una línea bajo el calendario lo dice. |
| **Tipo de cupón** | Cómo se leen los importes. Sin él, los días están, y un importe solo para un período que tiene su propio **Cupón por periodo**. |
| **Cupón anual** o **Cupón por periodo** | El importe de un cupón **Fijo**. |
| **Calendario de cupones** | Los importes de un cupón **Escalonado**, un tipo por cada tramo. |
| **Cupón por periodo**, actualizado en cada periodo | El importe de un cupón **Variable**, **Ligado a la inflación** o **Estructurado**. Un periodo sin valor queda *por fijar*. |
| **Prima de fidelidad** | Un segundo importe en el último día de pago, solo para quien mantiene el título desde la emisión hasta el vencimiento. |

Un bono **Cupón cero**, o uno que paga **Al vencimiento**, no tiene cupones que enumerar: el gráfico muestra solo su
vencimiento.

---

## 🔌 De dónde proceden los datos {: #where-from }

Cada activo lee su perfil de sus propios **enriquecedores**, fuentes como justETF, Yahoo Finance o Borsa Italiana, en
un orden que tú eliges. Leen una vez a la semana, y siempre que se lo pidas.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="enrichers-window" alt="La ventana Enriquecedores del activo, para un activo sin enriquecedores: justETF y ESMA reconocidos y elegidos, Yahoo Finance encontrado solo por su ticker y descartado, con el buscador en línea abierto y tres listados de Yahoo Finance, cada uno listo para añadir con +" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- 🔌 **[Enriquecedores](enrichers.md){: #enrichers }** — qué fuentes existen, cómo [elegirlas](enrichers.md#choose-enrichers){: #choose-enrichers } y
  [cuándo se lee el perfil](enrichers.md#when-read){: #when-read }
- 🔄 **[Realinear](realign.md){: #refresh }** — volver a leer un activo, o [todos ellos](realign.md#refresh-all){: #refresh-all }; qué hacer cuando un
  activo [no tiene enriquecedor](realign.md#no-enricher){: #no-enricher }
- ✏️ **[Corregir los datos y consultar el pasado](changes.md)** — [escribir un valor a mano](changes.md#edit-data){: #edit-data }, los
  [últimos cambios](changes.md#latest-changes){: #latest-changes } y el [historial](changes.md#data-history){: #data-history } de cada elemento

---

## 🔗 Relacionado

- 🗂️ **[Clasificación](../classification.md)** — La distribución sectorial y geográfica en detalle
- ➕ **[Crear y editar](../../create-edit/index.md)** — El formulario del activo, donde se eligen los enriquecedores
- 🔌 **[Proveedores](../../providers/index.md)** — justETF, Yahoo Finance, Borsa Italiana, CoinGecko y las demás fuentes
- 🕐 **[Planificador de datos de mercado](../../../../admin/settings/scheduler.md#market-data-scheduler)** — Para administradores: el día y la hora de la lectura semanal
