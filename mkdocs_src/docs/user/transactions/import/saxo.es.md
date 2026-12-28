# <img src="https://home.saxo/favicon.ico" alt=""> Saxo

!!! warning "Beta — comentarios bienvenidos"

    Este plugin se ha escrito a partir de los **archivos de ejemplo** y actualmente está en **beta**. Estaremos encantados de recibir cualquier informe para mejorarlo o para actualizar la documentación sobre cómo obtener la exportación.

## 📥 Cómo Exportar

Exporta tu historial de transacciones en formato **CSV** desde Saxo e impórtalo en LibreFolio. Para el proceso guiado paso a paso, consulta la **[Guía de Importación](how-to/index.md)**.

## 📝 Notas

- Escrito a partir de los archivos de ejemplo — puede que algunos casos límite aún no estén cubiertos.
- Una operación con el precio en una moneda distinta de la del instrumento se deja fuera, con un aviso: la moneda nunca se adivina.
- Una fila cuyo importe tiene el signo equivocado para su tipo (una venta o un dividendo que retiran dinero, una compra o una comisión que lo aportan) se deja fuera, con un aviso: el signo nunca se invierte. Introdúcela a mano.
- ¿Has encontrado un problema o quieres documentar los pasos de exportación? [Abre un informe](../../../community/contribute.md) — ¡las contribuciones son bienvenidas!
