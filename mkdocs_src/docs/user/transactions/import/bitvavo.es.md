# <img src="https://bitvavo.com/favicon-32x32.png?v=7ba51b544a17c10de8defa086df79917" alt=""> Bitvavo

!!! warning "Beta — se agradecen los comentarios de la comunidad"

    Este plugin se creó a partir de **archivos de exportación de ejemplo** y actualmente está en **beta**. Agradecemos cualquier informe para mejorarlo o para actualizar la documentación sobre cómo obtener la exportación.

## 📥 Cómo exportar

Exporta tu historial de transacciones como **CSV** desde Bitvavo y súbelo a LibreFolio. Para ver el flujo de importación paso a paso, consulta la **[Guía de importación](how-to/index.md)**.

## 📝 Notas

- Creado a partir de exportaciones de ejemplo — puede que algunos casos límite aún no estén cubiertos.
- Una comisión en euros es una fila **Comisión** [vinculada a su operación](../form.md#linked-charges). El importe de una compra
  o de una venta es solo la operación: junto con la comisión da el `Received / Paid Amount` del archivo.
- Las **recompensas de staking** (estado `Distributed`) se importan como transacciones de tipo **Recompensa**: las unidades que recibiste, sin efectivo.
  El archivo no les asigna ningún valor: en el espacio de trabajo masivo, **Rellenar desde el historial de precios** escribe el cierre del activo de ese
  mismo día, por unidad, en la moneda del precio. Un día sin precio almacenado queda para que lo rellenes tú; los valores
  siempre se pueden cambiar.
- Una fila cuyo importe tiene el signo equivocado para su tipo (una venta o un dividendo que retiran dinero, una compra que lo aporta) se deja fuera, con un aviso: el signo nunca se invierte. Introdúcela a mano.
- ¿Has encontrado un problema o quieres documentar los pasos de la exportación? [Envía un informe](../../../community/contribute.md) — ¡las contribuciones son bienvenidas!

??? info "Datos de una versión anterior"

    Una compra o una venta puede incluir la comisión en el importe y tener también una fila **Comisión** para la misma
    comisión, que así se cuenta dos veces. Elimina esas transacciones e importa de nuevo el archivo.
