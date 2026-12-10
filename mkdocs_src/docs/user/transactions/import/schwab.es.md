# <img src="https://www.schwab.com/favicon.ico" alt=""> Charles Schwab

!!! info "Beta"

    Este complemento se encuentra en fase **Beta**: ha sido probado con archivos de muestra, pero podrían existir casos límite.

## 📥 Cómo exportar

Para exportar tu historial de transacciones desde Charles Schwab:

1. Inicia sesión en tu [Charles Schwab Client Portal](https://www.schwab.com).
2. Ve a la pestaña **Accounts** y selecciona **History**.
3. Selecciona la cuenta que deseas exportar (si tienes varias cuentas).
4. Selecciona el rango de fechas deseado.
5. Haz clic en el enlace **Export** (generalmente ubicado en la esquina superior derecha de la tabla de transacciones) y selecciona **CSV**.
6. Guarda el archivo en tu computadora.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
 <!-- [Screenshot Placeholder: Charles Schwab Portal - History tab and Export link] -->
</div>

## ⚠️ Errores comunes

!!! warning "Do Not Modify Headers"

    El analizador BRIM omite sin mensaje una fila con **Action** vacía, y omite con una advertencia una fila con **Action** desconocida o con una fecha no válida. No edites manualmente la exportación.

## 📝 Notas

- Soporta parámetros de CSV con formato de EE. UU. (estructuras de fecha MM/DD/AAAA y listados de moneda USD).
- Analiza transacciones de compra/venta, pagos de dividendos, reinversiones (las filas de efectivo y de acciones de un dividendo reinvertido) e intereses acreedores.
- **Wire Funds**, **MoneyLink Transfer** e **Internal Transfer** se convierten en un depósito o un retiro según el signo de **Amount**; **Wire Sent** es un retiro.
- **Advisor Fee** y **ADR Mgmt Fee** se convierten en comisiones; **Foreign Tax Paid** se convierte en un impuesto.
- Una fila de dividendo sin ticker (por ejemplo, de un fondo monetario) se importa como interés, con una advertencia.
- Las operaciones corporativas (Stock Split, Reverse Split, Stock Merger, Name Change, Spin-Off, Journaled Shares, Conversion, Stock Div Dist) se importan como ajustes con la etiqueta `corporate-action`; una fila con cantidad 0 se omite con una advertencia.
- Un valor **Fees & Comm** distinto de cero se importa como una fila de comisión independiente.

## ⚠️ Límites {: #limits }

- **La comisión cuenta dos veces.** El **Amount** de una compra o una venta ya incluye el valor **Fees & Comm**, y ese valor también se importa como una fila **Comisión** independiente. Hasta que LibreFolio vincule las dos, tu efectivo queda por debajo del de Schwab en la suma de esas comisiones. Tras la importación, elimina las filas **Comisión**, o quita la comisión del importe de cada operación y conserva la comisión, [vinculada a la operación](../form.md).

## 🔗 Referencia para desarrolladores

→ [Proveedor de Charles Schwab — Detalles de implementación](../../../developer/backend/brim/providers_list.md)
