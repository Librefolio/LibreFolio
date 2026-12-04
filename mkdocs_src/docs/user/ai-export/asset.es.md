# 🧠 Exportación IA del activo

Exporte un activo, con su historial de mercado y, si lo posee, su posición, para preguntar a una IA sobre el activo o sobre su posición en él. Las opciones y cómo pegar se encuentran en el [resumen de la exportación IA](index.md).

---

## 📍 Dónde encontrarlo

En la página de detalle de un activo, seleccione **Exportación IA** en la barra de herramientas de la página. Se abre primero en **Análisis de mercado del activo**.

La exportación abarca el activo abierto en la página, en la moneda que muestra la página, con el último día del rango de fechas de la página como fecha de exportación. Su posición contabiliza los brókeres que posee con una participación superior al 0 %, cada uno a **su participación**, tanto en las posiciones como en los lotes FIFO; los brókeres que solo se comparten con usted quedan excluidos. El panel [Análisis de lotes FIFO](../dashboard/positions.md#fifo-lots-analysis) de la aplicación muestra, en cambio, los importes íntegros de cada bróker, por lo que los lotes de ese panel y los de la exportación pueden diferir en un bróker del que sea copropietario.

Si no posee ningún bróker, las exportaciones que leen su posición se detienen con un mensaje que lo indica; **Solo historial de mercado (sin posiciones)** y **Análisis de mercado del activo** siguen funcionando.

---

## 📤 Datos de exportación

| Opción | Qué obtiene |
| :--- | :--- |
| **Posición e historial de mercado (completo)** | Su posición en el activo (coste, valor, P&L, desempeño, lotes FIFO), un contexto de mercado compacto y caída |
| **Solo historial de mercado (sin posiciones)** | Precios, rendimientos, indicadores, estados, eventos y caída, sin su posición |

---

## 🎯 Análisis

| Análisis | Qué hace la IA |
| :--- | :--- |
| **Revisión de posición** | Revisa el valor, el coste, el P&L, los brókeres y los lotes de su posición, con contexto de mercado; requiere una posición en el activo |
| **Análisis de mercado del activo** | Analiza el historial de precios, los rendimientos, la tendencia, el impulso, la volatilidad, la caída y los eventos |

---

## 🔗 Relacionado

- 🧠 **[Resumen de la exportación IA](index.md)** — opciones, cómo pegar y privacidad
- 🔍 **[Página de detalle del activo](../assets/detail/index.md)** — donde comienza la exportación
