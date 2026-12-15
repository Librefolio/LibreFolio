# <img src="https://www.coinbase.com/favicon.ico" alt=""> Coinbase

!!! info "Beta"

    Este complemento está en fase **Beta**: ha sido probado con archivos de muestra, pero pueden existir casos límite.

## 📥 Cómo exportar

Para exportar tu historial de transacciones desde Coinbase:

1. Inicia sesión en tu [cuenta de Coinbase](https://www.coinbase.com).
2. Haz clic en tu foto de perfil en la esquina superior derecha y selecciona **Taxes** o **Statements**.
3. En la sección **Reports**, localiza **Transaction History**.
4. Haz clic en **Generate Report**, selecciona **CSV** como tipo de archivo y elige el rango de fechas deseado.
5. Una vez que el informe esté listo, descarga el archivo CSV en tu computadora.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
 <!-- [Screenshot Placeholder: Coinbase Taxes/Reports - Generate Transaction History CSV report] -->
</div>

## ⚠️ Errores comunes

!!! warning "Tipo de informe incorrecto"

    Asegúrate de descargar el informe de **Transaction History**. Otros informes (como Tax Statements, Balance Summaries o informes específicos de Asset Ledger) tienen una estructura diferente y no se analizarán correctamente.

!!! warning "Conversiones USD/EUR"

    El analizador de Coinbase procesa intercambios de criptomonedas, compras, ventas y comisiones. Asegúrate de que la moneda de visualización de tu cuenta coincida con la moneda principal de tu cartera de LibreFolio para evitar discrepancias en el tipo de cambio.

## 📝 Notas

- Importa compras, ventas y recompensas. Las filas **Send** y **Receive** se omiten: son transferencias entre carteras, no operaciones.
  Las filas **Convert** (una moneda cambiada por otra) se excluyen, con un aviso: introdúcelas a mano. Una comisión en la columna `Fees and/or Spread` se convierte en una transacción **Comisión**
  independiente junto a su fila.
- Los **ingresos por staking, ingresos por recompensas y recompensas por aprendizaje** se importan como transacciones **Recompensa**: las unidades que recibiste,
  sin efectivo, al valor que Coinbase da en la columna `Subtotal` (el valor de una unidad es `Subtotal` ÷ cantidad).
  Ese valor es a la vez su coste de compra y tu ingreso.
- La moneda de cada fila es la de la columna `Price Currency`; una fila con importe y sin moneda se deja fuera, con un aviso. Los símbolos €, $ y £ se
  quitan de los importes.

??? info "Datos de una versión anterior"

    Las recompensas importadas con una versión anterior son transacciones **Ajuste**. Al importar de nuevo su archivo, cada
    recompensa se marca como probable duplicado de esa fila y se deja sin seleccionar: nada se cuenta dos veces.

## ⚠️ Límites {: #limits }

- **La comisión cuenta dos veces.** El importe de una compra o una venta es la columna `Total (inclusive of fees and/or spread)`, que ya incluye la comisión, y la columna `Fees and/or Spread` también se importa como una fila **Comisión** independiente. El importador no vincula las dos, así que tu efectivo queda por debajo del de Coinbase en la suma de esas comisiones. Tras la importación, elimina las filas **Comisión**, o fija el importe de cada operación en su `Subtotal` y conserva la comisión, [vinculada a la operación](../form.md#linked-charges).

## 🔗 Referencia para desarrolladores

→ [Proveedor de Coinbase — Detalles de implementación](../../../developer/backend/brim/providers_list.md)
