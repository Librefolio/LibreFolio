# <img src="https://avanza.se/favicon.ico" alt=""> Avanza

!!! warning "Beta — comentarios bienvenidos"

    Este plugin se ha escrito a partir de los **archivos de ejemplo** y actualmente está en **beta**. Estaremos encantados de recibir cualquier informe para mejorarlo o para actualizar la documentación sobre cómo obtener la exportación.

## 📥 Cómo Exportar

Exporta tu historial de transacciones en formato **CSV** desde Avanza e impórtalo en LibreFolio. Para el proceso guiado paso a paso, consulta la **[Guía de Importación](how-to/index.md)**.

## 📝 Notas

- Una comisión que Avanza devuelve (una fila **Övrigt** «Återbetalning … avgift» con importe positivo) es un **Interés**, descrito *Fee refund*, y una nota las enumera. Cualquier otra fila **Övrigt** se deja fuera, con un aviso.
- Una fila con importe y sin moneda se deja fuera, con un aviso: la moneda nunca se adivina.
- Escrito a partir de los archivos de ejemplo — puede que algunos casos límite aún no estén cubiertos.
- Una fila cuyo importe tiene el signo equivocado para su tipo (una venta o un dividendo que retiran dinero, una compra que lo aporta) se deja fuera, con un aviso: el signo nunca se invierte. Introdúcela a mano.
- ¿Has encontrado un problema o quieres documentar los pasos de exportación? [Abre un informe](../../../community/contribute.md) — ¡las contribuciones son bienvenidas!
