# 🔁 Revincular eventos {: #relink-events }

Un dividendo, un pago de intereses o un ajuste pueden vincularse al **evento** del activo (el dividendo que anunció el proveedor, un desdoblamiento…). El vínculo se pierde cuando [cambiar la divisa de un activo](../assets/create-edit/edit.md#changing-the-currency) elimina los eventos a los que apuntaba, y un dividendo que registraste antes de descargar su evento nunca tuvo uno. **Revincular eventos**, en la barra de herramientas situada sobre la tabla, encuentra esas transacciones y propone el evento que se debe vincular.

La ventana lista tus **dividendos, intereses y ajustes** que tienen un activo pero ningún evento, en los brókeres donde eres al menos editor, de los más recientes a los más antiguos. Cada fila muestra el activo, la fecha, el tipo y lo que se encontró:

| Lo que ves | Significado | Qué puedes hacer |
|--------------|---------|-----------------|
| **Un evento ese día** | Exactamente un evento del mismo activo, el mismo día y del tipo correspondiente | **Vincular** la fila |
| **Ningún evento ese día** | El activo no tiene ese evento ese día | Nada aquí: añade el evento o vincula otro en la transacción |
| **N eventos ese día** | Más de un candidato | Nada aquí: LibreFolio nunca adivina. Elige el correcto en la transacción |

**Vincular todas las filas con un evento** vincula de una vez todas las filas del primer tipo, en un único guardado: si alguna se rechaza, no se vincula ninguna. No se vincula nada a menos que hagas clic.

!!! info "El evento debe tener la misma fecha"

    Un candidato solo se propone si es **del mismo día** que la transacción. También debe ser el mismo activo y del tipo correspondiente: un dividendo con un dividendo, un pago de intereses con un evento de intereses, un ajuste con un ajuste de precio o un desdoblamiento.

    Por ejemplo, registraste un dividendo el **12 de marzo**. Se propone un evento del mismo activo con fecha **12 de marzo**. Un evento con fecha **10 de marzo** **no** se propone, aunque sea el único cercano: la fila muestra *Ningún evento ese día*.

    Esto es lo que ocurre cuando tu bróker abonó el dividendo unos días después del evento. Abre la transacción y elige tú mismo el evento en **Evento vinculado** ([Formulario de transacción](form.md)).
