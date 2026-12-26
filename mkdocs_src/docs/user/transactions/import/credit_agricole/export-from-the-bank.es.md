# 📤 Exportar desde el banco {: #export-from-the-bank }

Crédit Agricole muestra tus operaciones en dos listas, y LibreFolio necesita ambas: los **movimientos de la cuenta**, tan atrás como permita el banco, y los **movimientos de valores**, desde el día en que se abrió tu dossier. Descárgalas como se indica a continuación y después [súbelas juntas](index.md#upload-the-set).

## 💳 Exporta los movimientos de la cuenta

Esta es la lista de tu efectivo real — salario o pensión, transferencias, facturas, impuestos, comisiones, cupones y dividendos — de los últimos **dos años**.

!!! tip "Prefiere el archivo Excel"

    **SCARICA EXCEL** añade, encima de la tabla, tu **Saldo Iniziale** y **Saldo Finale** (el saldo al inicio y al final del periodo). LibreFolio los usa para iniciar tu efectivo desde el importe correcto y para comprobarlo con el banco. El CSV no tiene saldos.

### 📄 Paso 1 — Abre la lista de movimientos

En la banca en línea, abre **Conti** en el menú superior y elige **Lista movimenti**. Si tienes varias cuentas, elige la tuya en **Seleziona rapporto**.

![Crédit Agricole — inicio, sección de actividad de la cuenta corriente](../../../../static/broker-guides/CreditAgricole/MovimentiContiTotali/01C_CA_HomeContiMovimenti.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### 🗓️ Paso 2 — Elige el periodo

Haz clic en **Ricerca avanzata**, establece **Data contabile (Dal)** y **Data contabile (Al)** en la ventana más amplia que permita el banco (dos años) y luego haz clic en **CERCA**.

![Crédit Agricole — lista de movimientos de la cuenta](../../../../static/broker-guides/CreditAgricole/MovimentiContiTotali/02C_CA_ListaMovimentiConti.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### 💾 Paso 3 — Descarga el archivo

Debajo de la lista, haz clic en **SCARICA EXCEL** (mejor) o en **SCARICA CSV**, e importa el archivo sin abrirlo ni editarlo.

![Crédit Agricole — exportación de movimientos de la cuenta con aviso de periodo](../../../../static/broker-guides/CreditAgricole/MovimentiContiTotali/03C_CA_ExportMovimentiContiConWarning.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

??? warning "✂️ Exportar por bloques — cuando el banco muestra solo los primeros resultados"

    Cuando la lista dice **Stai visualizzando i primi … risultati**, se ha cortado y faltan los movimientos más antiguos. Exporta el periodo por bloques:

    1. Descarga el bloque tal como está.
    2. Anota la fecha de su movimiento **más antiguo**.
    3. Establece **Data contabile (Al)** en esa fecha, haz clic en **CERCA** y vuelve a descargar.
    4. Repite hasta que un bloque llegue al inicio de tu periodo.

    Sube todos los bloques junto con el archivo de valores. Puedes descargar el mismo periodo más de una vez, y los bloques pueden solaparse: una fila que está en dos archivos cuenta una sola vez, y cuando dos archivos cubren el mismo día se usa el que tiene más filas.

## 📂 Exporta los movimientos de valores

La lista de lo que ocurrió en tu cuenta de valores: cupones, compras, reembolsos de fondos, bonos vencidos y valores traspasados desde otro dossier.

### 📂 Paso 1 — Abre los movimientos de valores

Abre **Portafoglio** en el menú superior y elige **Lista Movimenti**.

![Crédit Agricole — inicio, selección de la sección Cuenta de Valores](../../../../static/broker-guides/CreditAgricole/MovimentiSoloTitoli/01_CA_HOME_selezionePagina.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### 🗓️ Paso 2 — Elige el periodo

Establece **Data Operazione (Dal)** en el **inicio de tu dossier** y **Data Operazione (Al)** en hoy: así tus posiciones y tus cupones están completos.

Las operaciones anteriores al inicio de la exportación de la cuenta se importan con [su propio efectivo](before-your-account-export.md), porque el efectivo de esa época no está en la lista de la cuenta.

![Crédit Agricole — lista de actividad de valores con selector de periodo](../../../../static/broker-guides/CreditAgricole/MovimentiSoloTitoli/02_CA_ListaMobimentiPeriodo.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### 💾 Paso 3 — Descarga el archivo

Haz clic en **CERCA**, luego en **SCARICA EXCEL** o en **SCARICA CSV**, e importa el archivo tal como está.

![Crédit Agricole — zona de exportación de actividad de valores](../../../../static/broker-guides/CreditAgricole/MovimentiSoloTitoli/03_CA_ExportZone.jpeg){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

<nav class="lf-step-nav" markdown>
[← Crédit Agricole](index.md){ .lf-step-nav__prev }
[Antes de la exportación de la cuenta →](before-your-account-export.md){ .lf-step-nav__next }
</nav>
