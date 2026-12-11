# 🛡️ Pestaña Riesgo

La pestaña **Riesgo** del [Panel](../index.md) muestra cuán arriesgada es tu cartera mediante preguntas sencillas: desde lo que realmente ocurrió hasta lo que podría ocurrir. Se sitúa entre **Asignación** y **Transacciones**, y la página de cada bróker tiene la misma pestaña, solo para ese bróker.

Cada bloque de abajo sigue un mismo patrón: qué responde, una captura de pantalla, sus herramientas y cómo leerlas.

- 📉 **[¿Cuánto puede doler?](hurt.md){: #how-much-can-it-hurt }** — las pérdidas por las que pasó realmente tu cartera
- 📈 **[¿Cómo se mueve?](move.md){: #how-does-it-move }** — el gemelo positivo del primero: los mejores momentos del periodo y cómo fueron los días
- 🧩 **[¿Estoy tan diversificado como creo?](diversification.md){: #diversification }** — qué posiciones concentran el riesgo y cuáles se mueven juntas
- ⚖️ **[¿Me pagan por este riesgo?](paid.md){: #being-paid }** — rentabilidad frente al riesgo, posición por posición y frente a un índice de referencia
- 🔮 **[¿Y si…?](what-if.md){: #what-if }** — una crisis pasada, un choque que elijas o una simulación
- 🚩 **[Avisos y datos faltantes](#notices)** — qué faltaba en los datos y qué hacer al respecto

---

## 🚩 Avisos y datos faltantes {: #notices }

Una cifra de riesgo es tan buena como los precios que la respaldan. Cuando faltan datos o son antiguos, la pestaña lo indica, y qué cambió a causa de ello.

**Herramientas mostradas**

- **Calidad de datos** — precios y tipos de cambio que faltan o están desactualizados, y las posiciones que quedan fuera por ello → [Calidad de datos](../../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Cómo leerlo**

- **El banner superior** enumera los precios y tipos de cambio que faltan o están desactualizados: corrígelos con sus botones o con **Sincronizar** en la esquina superior derecha.
- **Un par de divisas sin ruta de tipo de cambio** recibe su propio botón en el banner, uno por par (información emergente **Añadir par FX**): abre la ventana **Añadir nuevo par de divisas** allí mismo, ya rellenada con ese par, y la pestaña se recalcula sola una vez guardado el par y descargados sus tipos de cambio → [Añadir un par de divisas](../../fx/add-pair.md)
- **El aviso encima de los bloques** indica qué resultados son parciales y por qué.
- **Un banner dentro de un bloque** nombra una cifra que no se pudo calcular, con el motivo.
- **Un guion (—)** significa que una cifra no se pudo medir: nunca significa cero.
- **Para volver a intentarlo**, pulsa **Actualizar** o vuelve a ejecutar la herramienta ¿Y si…?

---

## 🔎 Conviene saber {: #good-to-know }

- **La pestaña del Panel cubre tu cartera** —todos los brókeres en los que tienes una participación superior al 0 %, con tu porcentaje— durante el rango de fechas y la moneda del Panel. Un filtro de bróker la acota igual que acota las demás pestañas: entonces el riesgo es el de los brókeres que conserva el filtro, y un subtítulo lo indica.
- **En la página de un bróker**, la pestaña muestra los mismos bloques solo para ese bróker.
- **Cambiar el periodo o la moneda** recalcula todos los bloques y borra los resultados de ¿Y si…?: vuelve a ejecutar las herramientas.
- **La sección **Detalles del cálculo**, plegada al final de cada bloque, muestra en cuántos datos se basan las cifras.

---

## 📐 Tasa libre de riesgo {: #risk-free-rate }

**La tasa libre de riesgo**, junto a **Comparado con** en el bloque *¿Me pagan por este riesgo?* (en la pestaña de un único activo, bajo la línea con el periodo y la moneda), es lo que podrías ganar sin asumir riesgo: 0 % hasta que la establezcas, y se aplica al pulsar Intro o al salir del campo. Sharpe y Sortino cuentan la rentabilidad por encima de ella; **Ganancias / pérdidas** y la semidesviación cuentan a partir de ella, y sus frases nombran la tasa utilizada. Es un único valor para todas las páginas de riesgo. El ⓘ que aparece junto a ella sugiere dónde consultar una: el último rendimiento de una letra del Tesoro a corto plazo → [ratio de Sharpe](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)

---

## 🔗 Relacionado {: #related }

- 🧪 **[Pestaña Correlación](../../assets/correlation/index.md)** — las mismas preguntas, aplicadas a una selección de activos que elijas
- 📚 **[Métricas de riesgo](../../../financial-theory/technical-analysis/risk-metrics/index.md)** — la teoría detrás de cada cifra; el icono de libro de cada bloque la abre
- 📊 **[Panel](../index.md)** — las otras pestañas, el rango de fechas, la moneda y el filtro de brókeres
- 🏦 **[Brókeres](../../brokers/index.md)** — la página de cada bróker, con su propia pestaña Riesgo
- 🛠️ **[Detalles técnicos](../../../developer/frontend/components/features/risk-lab/dashboard-risk-tab.md#dashboard-risk-tab)** — para desarrolladores: cómo funciona esta pestaña por dentro
