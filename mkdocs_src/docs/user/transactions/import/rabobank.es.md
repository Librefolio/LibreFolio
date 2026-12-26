# <img src="https://www.rabobank.com/static/msp/global-sites/rds/favicons/favicon-svg.svg" alt=""> Rabobank

!!! warning "Beta — comentarios bienvenidos"

    Este plugin se ha escrito a partir de los **archivos de ejemplo** y actualmente está en **beta**. Estaremos encantados de recibir cualquier informe para mejorarlo o para actualizar la documentación sobre cómo obtener la exportación.

## 📥 Cómo Exportar

Exporta tu historial de transacciones en formato **CSV** desde Rabobank e impórtalo en LibreFolio. Para el proceso guiado paso a paso, consulta la **[Guía de Importación](how-to/index.md)**.

## 📝 Notas

- Escrito a partir de los archivos de ejemplo — puede que algunos casos límite aún no estén cubiertos.
- **Rente** es **Interés**; los intereses que te cargan (importe negativo) pasan a ser una **Comisión**.
- **Dividendbelasting** (el impuesto retenido sobre un dividendo) es un **Impuesto** [vinculado](../form.md#linked-charges) al dividendo del mismo día y del mismo ISIN. Si no existe ese dividendo, o hay más de uno, queda como un **Impuesto** aparte.
- Una fila cuyo importe tiene el signo equivocado para su tipo (una venta o un dividendo que retiran dinero, una compra o una comisión que lo aportan) se deja fuera, con un aviso: el signo nunca se invierte. Introdúcela a mano.
- ¿Has encontrado un problema o quieres documentar los pasos de exportación? [Abre un informe](../../../community/contribute.md) — ¡las contribuciones son bienvenidas!
