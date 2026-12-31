# 🗓️ Calendario de cupones

¿Cuándo pagan tus bonos, cuánto, y ha llegado el dinero? La tarjeta **Calendario de cupones**, al final de la pestaña
**Resumen** del Panel, reúne los cupones de todos tus bonos.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="coupons-months" alt="La tarjeta Calendario de cupones en la vista Por mes: arriba Cobrado en el periodo, Esperados en los próximos 12 meses y Próximo cupón, después una barra por mes, llena para los cupones cobrados, clara para los esperados, y la tabla de los días de pago" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

La tarjeta aparece cuando has tenido al menos un activo de tipo **Bono** entre el inicio del rango de fechas y hoy. La
página de un bróker muestra la misma tarjeta para ese único bróker, con los
[importes completos](../brokers/index.md#broker-page-is-dashboard) en lugar de tu participación.

---

## ▶️ Leer tus cupones {: #read-your-coupons }

1. En la pestaña **Resumen**, baja hasta **Calendario de cupones**.
2. Elige **Por mes** o **Por bono**. La tarjeta recuerda tu elección.
3. Haz clic en un mes, o en un cupón de la línea de un bono: sus filas se resaltan en la tabla de abajo. Un segundo clic
   anula la elección.
4. Haz clic en una fila de la tabla para abrir el [perfil](../assets/detail/profile/index.md#coupons) del bono.

---

## 🔢 Las cifras de arriba {: #figures }

| Cifra | Qué te dice |
|-------|-------------|
| **Cobrado en el periodo** | Los cupones que has cobrado, antes de impuestos, entre los que se pagan en el rango de fechas. Debajo, cuántos del periodo están *no registrados*. |
| **Esperados en los próximos 12 meses, bruto** | Lo que tus bonos deberían pagar en los 12 meses posteriores al final del rango, antes de impuestos. Los cupones aún por fijar se cuentan aparte, no en el importe. |
| **Próximo cupón** | El primer día de pago desde el final del rango, los días que faltan y su bono. |

Un cupón pertenece a su **día de pago**, no al día en que el bróker lo abona: un cupón del 30 de junio abonado el 2 de
julio cuenta en junio.

??? info "Un rango de fechas que termina en el pasado"

    El próximo cupón, los días y los 12 meses se cuentan desde el final del rango, y una línea de la tarjeta lo indica.
    Los estados son siempre los de hoy. Los 12 meses pueden contener entonces cupones que ya has recibido: siguen en el
    importe esperado, y *ya cobrados* muestra cuánto ha llegado.

---

## 📊 Por mes {: #by-month }

Una barra por mes, hasta el último vencimiento: cuánto entra, y cuándo. Sus partes dicen en
qué punto está el dinero: llena es cobrado, clara es esperado, rayada con **?** está por fijar, ámbar con **!** debía
llegar y no tiene ningún cobro registrado.

## 📏 Por bono {: #by-bond }

Una línea por bono, desde su primer día de intereses hasta su vencimiento: qué bono paga, y desde cuándo es tuyo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="coupons-bonds" alt="La tarjeta Calendario de cupones en la vista Por bono: una línea por bono con una pista mientras lo tienes, una cápsula por cupón (cobrado o esperado), una bandera en el vencimiento y la señal de hoy, y después la tabla de los días de pago" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Una pista marca el tiempo en que tienes el bono. Un cupón pagado fuera de ella no era tuyo: es un punto que puedes
leer, y no tiene fila en la tabla.

En una línea con los cupones demasiado juntos, las cápsulas se estrechan y pierden el signo. Amplía para volver a verlo.

---

## 📋 Los días de pago {: #payment-days }

La tabla enumera cada cupón de tus bonos desde el inicio del rango de fechas hasta el vencimiento, y se abre en el
próximo. **Tu nominal** es lo que tenías al inicio del día de pago; para un cupón futuro, lo que tienes hoy. El importe
esperado se deriva de él.

Las filas del rango de fechas tienen un fondo de color, el mismo que el rango tiene en el gráfico **Por bono**.

!!! example "De 100 a tu nominal"

    Tienes 5.000 de nominal de un bono que paga 2,00 por 100, dos veces al año. Cada fila indica **Esperado, bruto 100,00
    EUR**. Cuando el cupón llega con 26,00 EUR de impuesto vinculado, **Cobrado** indica 100,00 EUR y, debajo, *neto
    74,00 EUR*.

Un impuesto en otra divisa se convierte a la del cupón al tipo de cambio del día en que llegó el cupón: 100,00 USD con
12,50 EUR de impuesto, a 1,10, son *neto 86,25 USD*. Sin ese tipo, la fila indica el bruto y ningún neto.

Los importes de una fila están en la divisa del bono. Las cifras de arriba y las barras están en la divisa del Panel.
El reembolso del capital no es un cupón: no está en ninguna fila ni en ningún total.

### 🎁 La prima de fidelidad {: #loyalty-bonus }

La **prima de fidelidad** de un bono, pagada al vencimiento, está en la fila del último cupón. Es solo para quien
mantiene el título desde la emisión hasta el vencimiento.

Tu importe esperado la cuenta sobre el nominal que has mantenido sin interrupción desde la fecha de devengo: el más bajo
que tuviste al final de un día. Cuando no coincide con tu nominal de ese día, la fila dice cuál es.

!!! example "La prima sobre lo que tenías desde el principio"

    Compras 10.000 de nominal en la fecha de devengo del bono, y otros 5.000 un año después. Con una prima de fidelidad
    de 0,80 por 100, el calendario la cuenta sobre 10.000: 80,00 EUR.

    Los cupones pagados después de la segunda compra cuentan sobre 15.000.

??? info "Un título heredado, o movido entre brókeres"

    El calendario puede mostrar una prima menor que la que te corresponde, porque ve una interrupción: una herencia, o un
    traslado entre brókeres con los dos movimientos en días distintos.

    En la página del bróker de destino, y cuando filtras el Panel por él, incluso un traslado hecho en un solo día es una
    interrupción.

### 🚦 Cuándo un cupón está cobrado o esperado {: #states }

| Estado | Cuándo lo ves |
|--------|---------------|
| **cobrado** | Una transacción **Interés** de ese bono corresponde al día de pago. |
| **esperado** | El día de pago es hoy o más adelante, tienes el bono y el importe se conoce. |
| **solo la fecha** | Igual que el anterior, pero el importe está aún por fijar, como en los próximos cupones de un bono a tipo variable. |
| **no registrado** | El día de pago ha pasado, el bono era tuyo y ningún interés le corresponde. |

Un interés corresponde al día de pago más cercano, desde 3 días antes hasta 15 días después. Si tiene un **Evento
Enlazado**, corresponde al día de pago más cercano al evento, por muy tarde que haya llegado el dinero.

**¿Un cupón sigue *no registrado*?** Añade la transacción **Interés** con el bono como activo, o importa el informe del
bróker que la contiene. Si el interés ya está pero lejos del día de pago, ábrelo y establece su
[**Evento Enlazado**](../transactions/form.md).

---

## 🧩 Cuando falta algo {: #missing }

Las líneas bajo la tabla nombran cada bono que el calendario no puede contar por completo:

| La tarjeta dice | Qué hacer |
|-----------------|-----------|
| *sin calendario; faltan: …* | Al perfil del bono le falta el **Vencimiento** o la **Frecuencia del cupón**. Haz clic en **Abrir el perfil** y [añádelos](../assets/detail/profile/index.md#coupons-missing). |
| *tus importes no se pueden calcular; faltan: …* | Las fechas están, los importes no. Haz clic en **Abrir el perfil** y [añade los datos que nombra](../assets/detail/profile/index.md#coupons-missing). |
| *prima de fidelidad no contada en los importes esperados: falta la fecha de devengo* | Los cupones se cuentan, la prima no. Haz clic en **Abrir el perfil** y añade la [**Fecha de devengo**](../assets/detail/profile/index.md#coupons-missing). |
| *faltan: la cantidad en nominal* | El precio del bono no es por 100 (**Unidades por precio unitario** en el [formulario del activo](../assets/create-edit/index.md)), así que su cantidad no se puede leer como un nominal. Si su precio es por 100, corrige ese campo. |
| *… no encontró su cupón* | Un interés del periodo está demasiado lejos de cualquier día de pago. Establece su **Evento Enlazado**, como arriba. |
| *Faltan los tipos de cambio …* | Los cupones que necesitan esos tipos quedan fuera de los totales. Si solo falta el tipo de cambio de un impuesto, falta el neto. [Sincroniza el par](../fx/sync.md). |

---

## 🔗 Relacionado

- 👤 **[Los cupones en el perfil de un bono](../assets/detail/profile/index.md#coupons)**: el calendario por 100 de nominal, y los datos que necesita
- 📊 **[Panel](index.md)**: el rango de fechas, la divisa y el filtro de brókeres que sigue la tarjeta
- 💸 **[Dividendos e intereses](../../financial-theory/instruments/transaction-types/dividend-interest.md)**: la transacción que registra un cupón
