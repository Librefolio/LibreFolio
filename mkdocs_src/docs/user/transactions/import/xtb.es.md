# <img src="https://www.xtb.com/favicon.ico" alt=""> XTB

!!! warning "Alpha — creado con un usuario, en proceso de mejora"

    Este plugin es una **primera versión**, creada a partir de un informe de historial real de XTB, compartido en la
    [incidencia #86](https://github.com/Librefolio/LibreFolio/issues/86): contenía depósitos y compras de ETF mediante un
    plan de inversión. Las ventas, los dividendos, los impuestos y los intereses siguen las mismas reglas, pero todavía
    no se han visto en un informe real: revísalos en la vista previa de importación e informa de cualquier anomalía.

LibreFolio importa el **History report** de XTB, el archivo Excel (`.xlsx`) que XTB genera desde su plataforma de escritorio y su
aplicación móvil.

## 📥 Cómo exportar

XTB genera el informe a petición y lo guarda en una lista, desde la que puedes descargarlo. Los pasos son los mismos en la
plataforma de escritorio y en la aplicación: elige tu dispositivo a continuación. Los datos personales están ocultos en las capturas de pantalla.

=== "Escritorio"

    **Paso 1 — Abre History y haz clic en Export**

    En **My Trades**, abre la pestaña **History** (el círculo) y luego haz clic en **Export** en la esquina superior derecha (la flecha).

    ![XTB escritorio — My Trades con la pestaña History rodeada y el botón Export señalado por una flecha](../../../static/broker-guides/xtb/xtb_desktop_1.png){ style="border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Paso 2 — Crea un nuevo informe**

    La ventana **History reports** enumera los informes que has generado antes (cada uno se puede volver a descargar). Haz clic en
    **New report**.

    ![XTB escritorio — ventana History reports, el botón New report señalado por una flecha](../../../static/broker-guides/xtb/xtb_desktop_2.png){ style="max-height: 520px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Paso 3 — Elige el periodo y genéralo**

    Establece **From** y **To**, mantén tu cuenta marcada y haz clic en **Generate**. Para importar todo tu historial, empieza
    **From** el día en que abriste la cuenta.

    ![XTB escritorio — ventana New report con las fechas From y To subrayadas y el botón Generate señalado por una flecha](../../../static/broker-guides/xtb/xtb_desktop_3.png){ style="max-height: 520px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Paso 4 — Descárgalo**

    Cuando el informe esté listo, haz clic en **Download report**. XTB guarda un archivo `.xlsx` cuyo nombre empieza por la moneda
    de la cuenta, por ejemplo `EUR_12345678_2025-01-01_2026-11-20.xlsx`.

    ![XTB escritorio — informe listo, el botón Download report señalado por una flecha](../../../static/broker-guides/xtb/xtb_desktop_4.png){ style="max-height: 520px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

=== "Móvil"

    **Paso 1 — Abre tu perfil**

    En la pantalla **Markets**, toca el botón de perfil en la esquina superior izquierda (la flecha).

    ![Aplicación XTB — pantalla Markets, el botón de perfil en la esquina superior izquierda señalado por una flecha](../../../static/broker-guides/xtb/xtb_mobile_1.png){ style="max-height: 560px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Paso 2 — Abre All operations history**

    En el menú de perfil, toca **All operations history** (el círculo).

    ![Aplicación XTB — menú de perfil, la entrada All operations history rodeada](../../../static/broker-guides/xtb/xtb_mobile_2.png){ style="max-height: 560px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Paso 3 — Toca el botón de descarga**

    En la pantalla **History**, toca el botón de descarga en la esquina superior derecha (el círculo).

    ![Aplicación XTB — pantalla History, el botón de descarga en la esquina superior derecha rodeado](../../../static/broker-guides/xtb/xtb_mobile_3.png){ style="max-height: 560px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Paso 4 — Crea un nuevo informe**

    **History reports** enumera los informes que generaste antes. Toca **New report**.

    ![Aplicación XTB — lista de History reports, el botón New report señalado por una flecha](../../../static/broker-guides/xtb/xtb_mobile_4.png){ style="max-height: 560px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Paso 5 — Elige el periodo y genéralo**

    Elige un rango (**All** importa todo tu historial) o establece **Date from** y **Date to**, mantén tu cuenta
    marcada y toca **Generate report**.

    ![Aplicación XTB — pantalla New report con los campos Date from y Date to subrayados y el botón Generate report señalado por una flecha](../../../static/broker-guides/xtb/xtb_mobile_5.png){ style="max-height: 560px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Paso 6 — Descárgalo**

    Cuando el informe esté listo, toca **Download report** y envía el archivo `.xlsx` al dispositivo en el que uses LibreFolio.

    ![Aplicación XTB — informe listo, el botón Download report señalado por una flecha](../../../static/broker-guides/xtb/xtb_mobile_6.png){ style="max-height: 560px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

Luego sube el archivo a LibreFolio: consulta la **[Guía de importación](how-to/index.md)**. Súbelo tal como lo guardó XTB, sin abrirlo
ni volverlo a guardar.

## 🔄 Qué se importa

El informe tiene tres hojas. LibreFolio lee las transacciones únicamente de **Cash Operations**: **Closed Positions** repite
las ventas ya incluidas allí, y **Open Positions** es una instantánea de hoy, que se usa para la moneda de la cuenta y como comprobación.

| En **Cash Operations** (**Type**) | Se importa como |
|:------------------------------------------|:----------------|
| *Stock purchase* | **Compra**: la cantidad del comentario (`OPEN BUY 0.1941 @ 168.22`), el importe tal como figura |
| *Stock sale* | **Venta** |
| *Deposit* / *Withdrawal* | **Depósito** / **Retiro** |
| *Dividend* | **Dividendo** |
| *Withholding tax*, *Free funds interests tax* | **Impuesto** |
| *Free funds interests* | **Interés** |
| *Commission*, *Fee* | **Comisión** |
| *Subaccount transfer* | No se importa (ver más abajo) |

Cualquier otro tipo (resultados de CFD, swaps, escisiones, transferencias a otra cuenta de XTB…) se omite, y una advertencia ámbar
enumera esas filas con un enlace para abrir una incidencia en GitHub.

**Signos tal como figuran.** LibreFolio mantiene el signo de cada **Amount**, nunca lo invierte. Una *Withholding tax* con un
importe positivo es un impuesto devuelto: se importa como **Interés** «Tax refund», sobre el mismo instrumento, por lo que cuenta en
tus ganancias, y una nota azul enumera esas filas. Una fila cuyo signo no encaja con su tipo de ninguna otra forma (un dividendo
o interés negativo, como una corrección, o una comisión positiva) se omite y se enumera en la advertencia ámbar para que la
revises.

## ⚠️ Conviene saber

- **Moneda de la cuenta.** Todos los importes del informe están en la moneda de tu cuenta, también para un ETF cotizado en dólares:
  XTB ya lo ha convertido. LibreFolio toma la moneda de la hoja **Open Positions** y registra todas las filas en esa moneda, sin conversión.
- **Ejecuciones parciales.** Un comentario como `OPEN BUY 2/2.1541 @ 151.66` significa 2 unidades de una orden de 2.1541, ejecutada en más
  de un tramo: cada tramo es su propia **Compra**, con su propio importe.
- **Planes de inversión.** Una cuenta de XTB tiene subcuentas: **My Trades** y **Investment Plans**. Un depósito llega a My
  Trades y pasa al plan de inmediato, como dos filas de *Subaccount transfer* (una de salida y otra de entrada). El dinero nunca sale
  de tu cuenta, así que LibreFolio omite ambas filas. Una fila de transferencia sin su opuesta se enumera en la advertencia ámbar.
- **Posiciones abiertas antes del informe.** Si la cantidad abierta de un ETF en **Open Positions** difiere de la suma de las compras y ventas del informe, una nota azul lo indica: el informe no empieza con la antelación suficiente. Genera de nuevo el informe desde
  el día en que abriste la cuenta (en la aplicación: **All**).
- **Fechas.** XTB escribe todas las horas en UTC; LibreFolio registra cada operación en ese día.
- **Solo el informe de Excel.** LibreFolio no lee el CSV de *Cash Operations* de xStation 5
  (`ID;Type;Time;Symbol;Comment;Amount`), que XTB ya no ofrece: genera el informe de Excel y súbelo tal como está.

??? info "Datos de una versión anterior"

    Las transacciones que una versión anterior importó desde ese CSV permanecen tal como están. Para evitar contarlas dos veces, genera el
    informe desde el día siguiente al de la última transacción que importaste, o elimina las transacciones de XTB que creó ese CSV e importa
    todo el historial desde el informe.

## 🔗 Referencia para desarrolladores

→ [Lista de proveedores BRIM](../../../developer/backend/brim/providers_list.md)
