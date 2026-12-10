# 📥 <img src="https://www.intesasanpaolo.com/favicon.ico" alt=""> Intesa Sanpaolo

!!! warning "Alpha — construido con un usuario, en proceso de pulido"

    Este plugin es una **primera versión**, construida sobre las exportaciones reales de un usuario — la lista de movimientos y
    la instantánea de cartera — que nos ayuda a pulirla. Revisa cada fila importada; cualquier aviso nos ayuda a mejorarla.

LibreFolio lee dos exportaciones de Intesa Sanpaolo, en **CSV** o **Excel (XLSX)**, tal como las descargas:

- la **lista de movimientos** — los cupones, dividendos, comisiones e impuestos de un período;
- la **instantánea de cartera** (*patrimonio*) — tus posiciones a su coste fiscal, y tu saldo de efectivo.

## 🧭 ¿Qué archivos debo importar?

=== "Cuenta completamente nueva"

    Importa la **lista de movimientos**: trae los cupones, dividendos, comisiones e impuestos. LibreFolio
    no extrae compras ni ventas de ella, así que añade tus compras a mano con el
    [formulario de transacción](../form.md), o con un archivo [CSV Genérico](generic-csv.md).

=== "Cuenta con historial (recomendado)"

    Intesa exporta aproximadamente **un año** de movimientos, y LibreFolio no extrae compras ni ventas de
    ellos. En su lugar, empieza por la instantánea de cartera:

    1. Importa la **instantánea de cartera**. Añade un **Depósito** por tu saldo de efectivo y un
       **Ajuste** por cada posición, a su coste fiscal, todos con fecha de la instantánea: la última
       fecha de cotización del informe.
    2. Establece la **Fecha de Apertura de Cuenta** del bróker a ese día. Los movimientos anteriores ya están contabilizados
       en la instantánea: el asistente los marca como **Antes de la apertura** y los omite
       ([cómo funciona](how-to/review.md#opening-date)).
    3. A partir de entonces, importa la **lista de movimientos** para los nuevos cupones, dividendos, comisiones e impuestos.

## 📥 Cómo exportar

### 🔍 Paso 1 — Abre la búsqueda avanzada

En la página de inicio de tu banca online, haz clic en **RICERCA AVANZATA**, junto a **Ultime Operazioni**.

![Intesa Sanpaolo — página de inicio, RICERCA AVANZATA junto a Ultime Operazioni](../../../static/broker-guides/IntesaSanPaolo/01_ISP_RicercaAvanzata.jpg){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### 🗓️ Paso 2 — Filtra y descarga los movimientos

Establece **Tipologia Operazione** en **Operazioni titoli**, elige el período en **Da** y **A**, haz clic en **APPLICA**, luego en **SCARICA EXCEL**.

![Intesa Sanpaolo — Tipologia Operazione establecida en Operazioni titoli, período, APPLICA y SCARICA EXCEL](../../../static/broker-guides/IntesaSanPaolo/02_ISP_FiltraExport.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### 📊 Paso 3 — Descarga la instantánea de cartera

Para una cuenta con historial, abre **Patrimonio** desde la página de inicio y descarga las posiciones de
tu *Deposito Amministrato*.

## 🔄 Qué se importa

| En la lista de movimientos (**Operazione**) | Se importa como |
|:---------------------------------------|:------------|
| *Cedole* (cupones) | **Interés**, vinculado al valor mencionado en **Dettagli** |
| *Dividend…* | **Dividendo**, vinculado de la misma forma |
| *Commission…* | **Comisión** |
| *Ritenut…*, *Imposta…*, *Bollo…* | **Impuesto** |

Cualquier otra operación —compras, ventas y movimientos bancarios cotidianos como pagos con tarjeta o transferencias
incluidos— no se importa: la fila va a la advertencia de filas no reconocidas, y una fila cuya
fecha o importe no se pueden leer va a la advertencia de filas que no se pueden leer. Ambas advertencias enumeran las
filas del archivo y tienen un enlace para abrir una issue en GitHub. Las filas en blanco y el pie del informe
se omiten en silencio. La importación nunca falla por estas filas.

De la **instantánea de cartera**: un **Ajuste** por cada posición (su cantidad, a su coste fiscal)
y un **Depósito** por el saldo de efectivo cuando no es cero, todos en la fecha de la instantánea.

## ⚠️ Conviene saber

- **Filtra por Operazioni titoli.** Sin ese filtro, cada pago con tarjeta o transferencia del
  período aparece en la advertencia de filas no reconocidas.
- **El mismo valor, dos nombres.** La lista de movimientos menciona un valor solo en texto libre, mientras que
  la instantánea proporciona su ISIN. Vincula ambos al mismo activo en el panel **Resolver Activos** de
  [Revisión](how-to/review.md).
- **Importes tal como están escritos.** Los movimientos conservan la divisa de su columna **Valuta**, y la instantánea
  está en euros: nada se convierte.
- **Mensajes.** Las dos advertencias de las filas que se dejan fuera están en tu idioma. Los demás mensajes están en
  italiano, como el informe: el que dice que una lista de movimientos no contiene ningún movimiento de valores que importar,
  y los de la instantánea de cartera.

## 🔗 Referencia para desarrolladores

→ [Arquitectura BRIM — notas de Intesa Sanpaolo](../../../developer/backend/brim/architecture/plugin_notes.md#plugin-intesa)
