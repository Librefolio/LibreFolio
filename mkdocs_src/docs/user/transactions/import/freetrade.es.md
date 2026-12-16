# <img src="https://cdn.prod.website-files.com/66289cd2c30bc8d40bd60733/66f526a076ad61485c78771c_favicon.png" alt=""> Freetrade

!!! info "Beta"

    Este plugin está en **Beta**: ha sido probado con archivos de muestra, pero podrían existir casos excepcionales.

## 📥 Cómo Exportar

Para exportar tu estado de transacciones desde Freetrade:

1. Abre la **aplicación Freetrade** en tu dispositivo móvil (o accede al portal web si está disponible).
2. Toca el icono de **Cuenta** en la esquina superior.
3. Desplázate hacia abajo y selecciona **Actividad**.
4. Toca el botón de **Exportar** (generalmente representado por un icono de descarga o compartir en la esquina superior).
5. Selecciona **CSV** como formato, elige el rango de fechas y exporta el archivo. Envíalo a tu ordenador.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
 <!-- [Screenshot Placeholder: Freetrade App - Account Activity Export CSV view] -->
</div>

## ⚠️ Errores Comunes

!!! warning "Export Format"

    Asegúrate de solicitar la exportación en **CSV** sin procesar. Los archivos PDF o capturas de pantalla de las transacciones no pasarán la validación.

## 📝 Notas

- Bróker con sede en el Reino Unido.
- Admite operaciones con acciones y ETF, dividendos, intereses sobre el efectivo (`INTEREST_FROM_CASH`, importados como una transacción de Interés), depósitos de efectivo y retiradas.
- En una compra o una venta, el `Stamp Duty` pasa a ser un **Impuesto** y el `FX Fee Amount` una **Comisión**, cada uno [vinculado a la operación](../form.md#linked-charges) y nombrado en su descripción. El efectivo de la operación es el `Total Amount` del archivo sin ellos. Vale desde esta versión: las transacciones importadas antes no se modifican.
- Un dividendo en la moneda de tu cuenta, con impuesto retenido, se importa bruto, con una fila de **Impuesto**
  [vinculada a él](../form.md#linked-charges), también cuando el impuesto se lo lleva todo. Ambas cifras son las del archivo.
- Un dividendo pagado en otra moneda es el `Total Amount` que recibiste, neto del impuesto, sin fila de Impuesto.
- Una **acción gratuita** (`FREESHARE_ORDER`) se importa como una transacción **Recompensa**: la acción que recibiste, sin efectivo, al
  `Price per Share in Account Currency` del archivo. Ese valor es a la vez su coste de compra y tu ingreso. Si ese
  precio está vacío, el valor queda en tus manos: la fila recibe una tarea pendiente bloqueante que pide el valor de una sola unidad el día en que
  se recibió, y no se importa hasta que lo introduces.
- Una fila con importe y sin moneda se deja fuera, con un aviso: la moneda nunca se adivina.
- Soporte multidivisa completo para activos en GBP, EUR y USD.

??? info "Datos de una versión anterior"

    Un dividendo en la moneda de la cuenta puede ser el importe neto, sin fila de **Impuesto**. El efectivo es correcto. Para obtener las filas separadas, borra esas transacciones y vuelve a importar el archivo:
    importar el mismo periodo sin borrarlas añade esas operaciones por segunda vez.
