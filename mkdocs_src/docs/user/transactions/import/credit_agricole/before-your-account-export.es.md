# 🕰️ Antes de la exportación de la cuenta {: #before-your-account-export }

Tu lista de valores puede remontarse más atrás que tu lista de la cuenta: el banco ofrece unos dos años de movimientos de la cuenta, pero la lista de valores llega hasta el día en que se abrió tu dossier. LibreFolio importa también esas filas de valores más antiguas, así que tus posiciones y tus cupones están completos.

## 📥 Lo que obtienes

Una fila de valores con dinero en un periodo que ningún archivo de la cuenta cubre (una compra, un cupón, un reembolso, un bono vencido) se importa **con su propio efectivo**, y su descripción termina con **[senza estratto conto]**.

- Una **compra** recibe un **Depósito** del mismo importe, el mismo día, colocado antes de la **Compra**.
- Un **reembolso** o un **bono vencido** recibe un **Retiro** del mismo importe, después de la **Venta**.
- Un **cupón** se importa neto, tal como lo muestra el archivo, sin ninguna fila adicional.

Un aviso informativo te indica cuántas filas se importaron así. Después, el saldo inicial de tu exportación de la cuenta corrige el resto.

!!! example "Una compra anterior a la exportación de la cuenta"

    Tu lista de valores empieza el 10/03/2023 con la compra de BTP Demo 2030 por 5,000.00 EUR. Tu lista de la cuenta empieza el 01/01/2025. LibreFolio importa un **Depósito** de 5,000.00 EUR y una **Compra** de 5,000.00 EUR el 10/03/2023: el efectivo nunca baja de cero y tu posición existe desde ese día.

!!! warning "Esos Depósitos y Retiros no son tu efectivo real"

    Solo sirven para que cada operación cuadre. Tu salario, tus facturas y tus transferencias de esos años no están en la lista, así que el efectivo de ese periodo no es el de tu banco.

## 📂 Solo el archivo de valores

El archivo de la cuenta es opcional. Con solo el archivo de valores, cada fila con dinero se importa de esta forma, y un aviso indica que no se subió ninguna exportación de la cuenta. Puedes añadir el archivo de la cuenta más tarde: consulta [Una segunda importación](#second-import).

## 🧮 Un saldo inicial que calcula LibreFolio {: #a-starting-balance-worked-out-for-you }

La exportación Excel indica tu **Saldo Iniziale**; el CSV no. Cuando un CSV empieza **antes** del primer saldo de tu archivo Excel, LibreFolio calcula el saldo del día anterior al inicio del CSV: el saldo del Excel, menos lo que movieron las filas de la cuenta que hay en medio. Una advertencia muestra la cifra y las dos fechas, para que puedas compararla con tu extracto bancario.

Los días entre ambos que ningún archivo de la cuenta cubre (un fin de semana, un mes que no descargaste) cuentan como días sin movimientos. La advertencia los nombra. Si el banco movió dinero esos días, la cifra es incorrecta: descarga el periodo que falta.

## 🔁 Una segunda importación {: #second-import }

- **Las filas ya importadas con la cuenta** se muestran en la tabla de revisión pero nunca se seleccionan: caen en días que una importación anterior ya contiene. Un aviso las cuenta.
- **Un archivo de la cuenta más antiguo añadido más tarde** puede cubrir días cuyas filas se importaron sin cuenta. Una advertencia dice cuántas y de qué periodo: elimina las transacciones de este bróker y vuelve a importar todos sus archivos juntos.

??? info "Datos de una versión anterior"

    Si importaste Crédit Agricole con una versión anterior y quieres el historial previo a tu exportación de la cuenta, elimina las transacciones de Crédit Agricole de este bróker y vuelve a importar.

<nav class="lf-step-nav" markdown>
[← Exportar desde el banco](export-from-the-bank.md){ .lf-step-nav__prev }
[Sube el conjunto →](index.md#upload-the-set){ .lf-step-nav__next }
</nav>
