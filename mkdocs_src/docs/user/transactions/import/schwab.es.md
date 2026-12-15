# <img src="https://www.schwab.com/favicon.ico" alt=""> Charles Schwab

!!! info "Beta"

    Este plugin está en **Beta** — se ha probado con archivos de ejemplo, pero pueden existir casos límite.

## 📥 Cómo exportar

Para exportar tu historial de transacciones desde Charles Schwab:

1. Inicia sesión en tu [Portal del cliente de Charles Schwab](https://www.schwab.com).
2. Ve a la pestaña **Accounts** y selecciona **History**.
3. Selecciona la cuenta que quieres exportar (si tienes varias cuentas).
4. Selecciona el rango de fechas deseado.
5. Haz clic en el enlace **Export** (normalmente situado en la esquina superior derecha de la tabla de transacciones) y selecciona **CSV**.
6. Guarda el archivo en tu equipo.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <!-- [Marcador de posición de captura de pantalla: Portal de Charles Schwab - pestaña Historial y enlace Exportar] -->
</div>

## ⚠️ Errores comunes

!!! warning "No modifiques los encabezados"

    El analizador de BRIM omite sin ningún mensaje una fila con el campo **Action** vacío, y deja fuera una fila con un valor **Action** desconocido o una fecha no válida, listándola en una advertencia con un enlace para abrir una incidencia en GitHub. No modifiques manualmente el archivo exportado.

## 📝 Notas

- Admite parámetros CSV con formato de EE. UU. (fechas con estructura MM/DD/YYYY e importes en USD).
- Interpreta las transacciones de compra/venta, los pagos de dividendos, las reinversiones (las filas de efectivo y de acciones de un dividendo reinvertido) y los intereses acreedores.
- **Wire Funds**, **MoneyLink Transfer** e **Internal Transfer** se convierten en un depósito o un retiro según el signo del campo **Amount**; **Wire Sent** es un retiro.
- **Advisor Fee** y **ADR Mgmt Fee** se convierten en comisiones; **Foreign Tax Paid** se convierte en un impuesto.
- Una fila de dividendo sin ticker (por ejemplo, de un fondo del mercado monetario) se importa como interés, con una advertencia.
- Las operaciones corporativas (Stock Split, Reverse Split, Stock Merger, Name Change, Spin-Off, Journaled Shares, Conversion, Stock Div Dist) se importan como ajustes con la etiqueta `corporate-action`; una fila con cantidad 0 se deja fuera y se lista en el mismo tipo de advertencia.
- Un valor distinto de cero del campo **Fees & Comm** se importa como una fila de comisión independiente.

## ⚠️ Límites {: #limits }

- **La comisión se cuenta dos veces.** El campo **Amount** de una compra o de una venta ya incluye el valor de **Fees & Comm**, y ese valor también se importa como una fila **Comisión** independiente. Hasta que LibreFolio vincule ambos, tu saldo de efectivo termina siendo inferior al de Schwab en la suma de esas comisiones. Después de la importación, o bien elimina las filas **Comisión**, o bien resta la comisión del importe de cada operación y conserva la comisión, [vinculada a la operación](../form.md#linked-charges).

## 🔗 Referencia para desarrolladores

→ [Proveedor de Charles Schwab — Detalles de implementación](../../../developer/backend/brim/providers_list.md)
