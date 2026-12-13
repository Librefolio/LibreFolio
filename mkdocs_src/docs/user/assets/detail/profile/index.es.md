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
  **Capitalización bursátil**, el **Rentabilidad bruta**, la **Duración modificada**, el **Cupón anual** y el
  **Vencimiento**.
- **Detalles**, por grupo:
    - **El fondo** — sociedad gestora, índice de referencia, replicación, tratamiento de rentas (acumulación o
      distribución), domicilio, divisa del fondo, fecha de constitución, comisión de gestión;
    - **La empresa** — sector, industria, país del emisor, sitio web, y los ingresos y el beneficio neto del último
      ejercicio fiscal, con ese año al lado (por ejemplo *78.057.000.000 € (ejercicio 2025)*);
    - **La moneda** — fecha de creación (el día del primer bloque), sitio web, categorías; solo en una
      criptomoneda (la nota de abajo);
    - **Identidad** — forma jurídica y tipo de emisor, junto al ISIN del activo, el ticker y otros identificadores (los libres, sin tipo, son una fila de chips);
    - **El bono** — cupón por periodo, frecuencia y tipo de cupón, cómputo de días, rendimiento neto, intereses devengados, emisor,
      lote mínimo, fecha de inicio de intereses, prima de fidelidad, calendario de cupones, condiciones de pago.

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
5. **Últimos cambios** — un panel, cerrado al principio ([abajo](changes.md#latest-changes)).
6. **Enriquecedores del activo** — los enriquecedores del activo en su orden, cada uno con un enlace a su página en la fuente, para comprobar un valor
   contra la fuente a simple vista. No se muestra cuando el activo no tiene ningún enriquecedor.

Conviene saber:

- Los valores **siguen el periodo** elegido en la parte superior de la página: la pestaña muestra el valor que cada elemento tenía al final de
  dicho periodo, y los gráficos de las tarjetas lo abarcan. Un elemento sin valor en el periodo indica *no disponible*.
- El tamaño del fondo, la capitalización bursátil, los rendimientos, la duración y los intereses devengados cambian en cada lectura. Cuando una fuente no ha
  confirmado alguno de ellos durante más de 30 días, se muestra *Confirmado el …, no actualizado* bajo el valor.
- Un **punto** en la pestaña **Perfil** significa que el activo no tiene enriquecedor: nada mantiene su perfil actualizado.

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
