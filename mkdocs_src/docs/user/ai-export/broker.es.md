# 🧠 Exportación IA del bróker

Exporta un bróker, con sus posiciones, efectivo, costes y lotes, para pedir a una IA una revisión, una explicación de su rendimiento o ideas sobre tus minusvalías fiscales. Las opciones y cómo pegar se explican en el [resumen de la exportación IA](index.md).

---

## 📍 Dónde encontrarlo

En la página de detalle de un bróker, selecciona **Exportación IA** en la barra de herramientas, junto a **Actualizar**: funciona desde cualquier pestaña. Se abre primero en **Revisión del bróker**.

La exportación abarca **solo ese bróker**, en la moneda que muestra la página, con el último día del intervalo de fechas de la página como fecha de exportación. Puedes exportar cualquier bróker que puedas abrir, incluido uno compartido contigo.

El bróker se contabiliza **entero**, tal como lo muestra su página: en un bróker del que eres copropietario, los importes, las posiciones y los lotes son del bróker entero, no de tu participación. Tu rol y tu participación están en los datos, y se le indica a la IA que aplique tu participación solo cuando se necesite tu propia parte. La [exportación del panel](portfolio.md), en cambio, contabiliza tu participación.

---

## 📤 Datos de exportación

| Opción | Qué obtienes |
| :--- | :--- |
| **Resumen e historial del bróker** | Posiciones, efectivo, concentración, rendimiento, flujos, costes, un resumen económico FIFO, un contexto de mercado compacto por activo y la caída |
| **Historial de activos del bróker** | Precios detallados, rentabilidades, indicadores, estados y eventos de los activos mantenidos en este bróker, con cobertura |

---

## 🎯 Análisis

| Análisis | Qué hace la IA |
| :--- | :--- |
| **Revisión del bróker** | Revisa las posiciones, el efectivo, la concentración, el rendimiento, los costes y el resumen económico FIFO, con contexto de mercado, en secciones fijas |
| **Rendimiento del bróker y factores impulsores del mercado** | Explica qué impulsó el resultado del bróker en el periodo, con noticias fechadas que verifica en la web para los movimientos que importan: usa una IA que pueda buscar en la web |
| **Estrategias de compensación de minusvalías** | Muestra qué representan los lotes FIFO de este bróker para tus minusvalías fiscales, pregunta qué necesita y después compara las alternativas |

**Rendimiento del bróker y factores impulsores del mercado** y **Estrategias de compensación de minusvalías** responden con la forma breve descrita en el [resumen](index.md#short-answers): primero la respuesta, en aproximadamente una página, y luego algunas preguntas de seguimiento que vale la pena plantear.

??? note "🧾 Estrategias de compensación de minusvalías — pregunta primero y luego compara"

    Tus minusvalías fiscales provienen de ti, nunca de los datos: una minusvalía realizada en LibreFolio puede que ya se haya utilizado, puede haber caducado o puede que no cuente a efectos fiscales. Se le indica a la IA que no adivine tu país ni tu régimen fiscal a partir de tu moneda, tus brókeres o tu idioma.

    - **Sin tus minusvalías fiscales**, la primera respuesta es breve: qué muestran los lotes de este bróker, un mapa de las posiciones que importan y hasta cinco preguntas: tu país de residencia fiscal y tu régimen; cada minusvalía aún utilizable, con su importe, caducidad y bróker; qué quieres hacer con ellas; las posiciones que no deben venderse; las ventas ya previstas para este año.
    - **Con ellas**, consulta en la web las normas de tu país que determinan la respuesta, cada una con su fuente y fecha, y compara las alternativas: dejar que las minusvalías caduquen, materializar plusvalías para aprovecharlas o materializar minusvalías a propósito cuando ese sea tu objetivo.

    Esta exportación contiene solo este bróker: tus lotes, plusvalías y minusvalías en otros brókeres no están incluidos. La IA lo indica y pregunta si tus minusvalías están en este bróker, ya que en muchos regímenes una minusvalía solo se compensa con una plusvalía en el mismo intermediario.

    **Aquí, las transferencias parecen operaciones.** Un lote que llegó de otro bróker se abre el día de la transferencia, y uno que salió se cierra al valor de ese día. Se advierte a la IA de esto: cuando los datos muestran transferencias, indica que algunas fechas de apertura y resultados realizados pueden ser transferencias, y te pregunta cuáles.

    Los lotes FIFO son el cálculo económico de LibreFolio, no tu situación fiscal legal: la IA califica una posición como candidata, nunca como deducible, y te indica que confirmes las normas con tu bróker o con un asesor.

---

## 🔗 Relacionado

- 🧠 **[Resumen de la exportación IA](index.md)** — opciones, pegado y privacidad
- 🏦 **[Brókeres](../brokers/index.md)** — la página de detalle del bróker y sus pestañas
