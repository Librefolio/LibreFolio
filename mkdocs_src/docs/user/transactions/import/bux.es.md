# <img src="https://bux.com/it/wp-content/themes/vo-theme/assets/images/favicon/favicon-32x32.png" alt=""> BUX

!!! warning "Beta — comentarios bienvenidos"

    Este plugin se ha escrito a partir de los **archivos de ejemplo** y actualmente está en **beta**. Estaremos encantados de recibir cualquier informe para mejorarlo o para actualizar la documentación sobre cómo obtener la exportación.

## 📥 Cómo Exportar

Exporta tu historial de transacciones en formato **CSV** desde BUX e impórtalo en LibreFolio. Para el proceso guiado paso a paso, consulta la **[Guía de Importación](how-to/index.md)**.

## 📝 Notas

- Un dividendo cuya fila da el importe bruto y el impuesto, y suman el importe neto, se importa bruto, con
  una fila de **Impuesto** [vinculada a él](../form.md#linked-charges), también cuando el impuesto se lo lleva todo.
- Cualquier otro dividendo es el importe neto, sin fila de Impuesto.
- Una fila con importe y sin moneda se deja fuera, con un aviso: la moneda nunca se adivina.
- Escrito a partir de los archivos de ejemplo — puede que algunos casos límite aún no estén cubiertos.
- Una fila cuyo importe tiene el signo equivocado para su tipo (una venta o un dividendo que retiran dinero, una compra que lo aporta) se deja fuera, con un aviso: el signo nunca se invierte. Introdúcela a mano.
- ¿Has encontrado un problema o quieres documentar los pasos de exportación? [Abre un informe](../../../community/contribute.md) — ¡las contribuciones son bienvenidas!

??? info "Datos de una versión anterior"

    Un dividendo puede ser el importe neto, sin fila de **Impuesto**. El efectivo es correcto. Para obtener las filas separadas, borra esas transacciones y vuelve a importar el archivo:
    importar el mismo periodo sin borrarlas añade esas operaciones por segunda vez.
