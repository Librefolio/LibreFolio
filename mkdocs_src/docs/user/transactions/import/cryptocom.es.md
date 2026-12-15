# <img src="https://crypto.com/favicon.ico" alt=""> Crypto.com

!!! warning "Beta — comentarios bienvenidos"

    Este plugin se ha escrito a partir de los **archivos de ejemplo** y actualmente está en **beta**. Estaremos encantados de recibir cualquier informe para mejorarlo o para actualizar la documentación sobre cómo obtener la exportación.

## 📥 Cómo Exportar

Exporta tu historial de transacciones en formato **CSV** desde Crypto.com e impórtalo en LibreFolio. Para el proceso guiado paso a paso, consulta la **[Guía de Importación](how-to/index.md)**.

## 📝 Notas

- Escrito a partir de los archivos de ejemplo — puede que algunos casos límite aún no estén cubiertos.
- Las **recompensas pagadas en un activo cripto** (recompensas de staking, intereses de Crypto Earn, cashback de la tarjeta) se importan como transacciones **Recompensa**:
  las unidades que recibiste, sin efectivo, al valor de la columna `Native Amount`, en la `Native Currency`.
  Ese valor es a la vez su coste de compra y tu ingreso. Una recompensa pagada en una divisa fiat se importa como interés.
- Solo se importan compras, ventas y recompensas. Un traspaso entre tu App wallet y el Exchange, y un lockup, mueven
  tus propias monedas dentro de Crypto.com: se omiten sin aviso. Cualquier otra fila (swaps, intercambios, depósitos,
  recargas de la tarjeta…) no se importa y aparece en un aviso con un enlace para abrir una incidencia en GitHub.
- Una recompensa que indica un valor pero ninguna cantidad de cripto que acreditar **no se importa**: un aviso nombra su fila, fecha y valor,
  para que puedas añadirla a mano si la recibiste.
- ¿Has encontrado un problema o quieres documentar los pasos de exportación? [Abre un informe](../../../community/contribute.md) — ¡las contribuciones son bienvenidas!

??? info "Datos de una versión anterior"

    Las recompensas en cripto importadas por una versión anterior son transacciones **Ajuste**. Importar de nuevo su archivo marca
    cada recompensa como probable duplicado de esa fila y la deja sin marcar: nada se cuenta dos veces.
