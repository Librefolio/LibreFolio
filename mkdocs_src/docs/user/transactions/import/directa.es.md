# <img src="https://www.directa.it/favicon.ico" alt=""> Directa SIM

## 📥 Cómo Exportar

LibreFolio soporta tanto el formato **CSV** como **XLSX** (Excel) exportados desde Directa SIM. Las capturas de pantalla a continuación son de escritorio, pero los pasos son similares en móvil.

### Step 1 — Abrir la lista de movimientos

Inicia sesión en [Directa](https://www.directatrading.com) y haz clic en la pestaña **CONTO** (❶). Luego haz clic en el icono de filtro/movimientos a la izquierda (❷) y selecciona el período deseado — ej. **6M** (❸).

![Directa SIM — pestaña CONTO, lista de movimientos, selector de período](../../../static/broker-guides/directa/Directa_1.png){ style="border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### Step 2 — Exportar como CSV o Excel

Haz clic en el icono de exportación (el icono de hoja de cálculo con la **X** verde) en la parte superior de la tabla. En el cuadro de diálogo, selecciona **File separato da virgole (csv)** (o la opción de Excel) y haz clic en **ESTRAI**.

![Directa SIM — cuadro de exportación, opción CSV seleccionada](../../../static/broker-guides/directa/Directa_2.png){ style="border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

Guarda el archivo e impórtalo en LibreFolio. Si eliges CSV, no lo abras ni lo vuelvas a guardar en Excel antes, ya que podría alterar el formato de los números.

## 📝 Notas

- Compatible con operaciones de acciones, bonos y ETF, dividendos, impuestos (*ritenute fiscali*) y comisiones de transacción.
- También importa cupones de bonos (*Cedola*) como **Interés**, filas *Coupon* como **Dividendo**, ingresos (*Conferimento*, *Bonifico*) como **Depósito** y retiradas (*Prelievo*) como **Retiro**.
- **Gastos enlazados a su operación.** Cada cargo se [vincula](../form.md#linked-charges) a la única fila por la que se pagó:
    - una comisión (*Commissioni*) o una tasa Tobin, a la compra o venta con la misma referencia de orden (*Riferimento ordine*);
    - una retención con etiqueta «Rit.…» y referencia de orden, como «Rit. etf», a la venta de esa orden;
    - una retención con etiqueta «Rit.…» sin referencia de orden, como «Rit.cedola obb.» o «Rit.provento etf», al dividendo o cupón de la misma fecha y el mismo valor.

    Sin esa fila, o con más de una, el cargo sigue siendo una **Comisión** o un **Impuesto** propios, igual que el impuesto de timbre (*Bollo*) y los demás impuestos. Cargos ya guardados sin vínculo: [Gastos de una importación](../linked-charges/index.md#import).
- **«Rit.provento etf» es un Impuesto**, vinculado a su dividendo como arriba.
- Se soportan tanto el formato **CSV** como **XLSX** (Excel) — no ods.
- Las operaciones de la cuenta están denominadas en EUR.
- Las filas que LibreFolio no puede leer (muy pocas columnas, una fecha que no entiende, un tipo de operación ausente o desconocido) no se importan: se indican en un aviso ámbar durante la importación, con un enlace para abrir una issue en GitHub.
- La exportación cubre hasta 3.000 filas por archivo. Para historiales más largos, exporta varios períodos e impórtalos en secuencia.

??? info "Datos de una versión anterior"

    Una fila «Rit.provento etf» importada por una versión anterior es un dividendo con importe positivo. Elimina una vez esos dividendos e importa de nuevo el archivo: el **Impuesto** llega como una fila propia, porque su dividendo ya está guardado, y puedes vincularlo desde la barra de selección.

## 🚧 Limitaciones conocidas

- **Otras retenciones sin referencia de orden.** El vínculo de una retención con su dividendo o cupón por fecha y valor se ha comprobado en extractos reales solo para «Rit.cedola obb.» y «Rit.provento etf». Otra etiqueta «Rit.…» sin referencia de orden sigue la misma regla, pero aún no se ha visto en una exportación real: revísala en la vista previa de la importación.
- **¿Algo no va bien?** [Abre una issue](https://github.com/Librefolio/LibreFolio/issues) con un archivo de ejemplo anonimizado.

