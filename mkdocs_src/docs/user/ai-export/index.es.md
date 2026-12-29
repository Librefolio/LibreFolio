# 🧠 Exportación IA

La exportación IA copia tus datos de LibreFolio como texto listo para pegar, con una pregunta enfocada si la quieres, para que puedas preguntar al asistente de IA que elijas sobre tu cartera, un bróker, un activo o un par de divisas. LibreFolio nunca contacta por sí mismo con ningún servicio de IA.

---

## 🎯 Para qué sirve

- **Revisar con cifras reales**: un bróker, una posición, un par de divisas y tu exposición a él.
- **Planificar**: inversiones recurrentes, un reequilibrio o cómo las pérdidas fiscales que vencen podrían compensar plusvalías.
- **Gestionar el riesgo**: si tiene sentido proteger tu cartera ahora y qué enfoque de gestión del riesgo encaja con el mercado del momento.
- **Explicar**: qué impulsó tu rendimiento, con fuentes fechadas.
- **Guardar una instantánea**: solo los hechos, listos para tu propia pregunta.

Lo que copias es contexto factual, no asesoramiento de inversión.

---

## 🚀 Ábrela

Selecciona **Exportación IA** (:material-brain:) en la barra de herramientas de una de estas páginas:

| Página | Qué abarca la exportación | Guía |
| :--- | :--- | :--- |
| **Panel** | Tu cartera, tal como la muestra el Panel | [Cartera](portfolio.md) |
| Una página de detalle de **Bróker** | Solo ese bróker | [Bróker](broker.md) |
| Una página de detalle de **Activo** | Ese activo y, si lo tienes, tu posición | [Activo](asset.md) |
| Una página de detalle de **FX** | Ese par de divisas y tu exposición directa a él | [FX](fx.md) |

La exportación lleva como fecha el **último día del rango de fechas de la página**: cambia esa fecha para exportar un momento anterior.

---

## 🧭 Elige qué exportar

El panel se abre con una elección lista para usar: cambia solo lo que necesites.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="ai-export" data-name="dialog-dataset" alt="Panel de exportación IA"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📤 Paso 1: Elige el tipo de exportación

En **Tipo de exportación**:

- **Exportar datos** copia solo los hechos, para guardarlos como instantánea o para hacer tu propia pregunta. Si los pegas solos, la IA solo confirma que los ha recibido, en el idioma de tu interfaz, quizá enumerando los temas principales; si haces una pregunta en el mismo mensaje, responde a esa pregunta.
- **Solicitar análisis** añade una tarea enfocada, reglas para la IA y cómo dar forma a la respuesta.

### 🗂️ Paso 2: Elige un conjunto de datos o un análisis

Abre **Conjunto de datos o análisis**: cada entrada tiene una descripción de una línea. Cada página ofrece una exportación de datos general, un historial de mercado detallado y entre dos y seis análisis, enumerados en las guías anteriores.

### 🔍 Paso 3: Define el nivel de detalle

Elige **Compacto**, **Estándar** (el predeterminado) o **Completo**. Los tres abarcan los mismos activos y el mismo periodo; se diferencian en cuántos puntos conservan las tablas de historial y en qué indicadores incluyen:

- **Compacto** agrupa los precios en intervalos de hasta 30 días (hasta 84 días para los indicadores más lentos) e incluye solo los principales indicadores técnicos;
- **Estándar** agrupa los precios en intervalos de hasta 14 días (28 para los indicadores más lentos) e incluye todos los indicadores;
- **Completo** agrupa los precios en intervalos de hasta 7 días (14 para los indicadores más lentos) e incluye todos los indicadores. Puede ser muy largo.

### 📅 Paso 4: Define el periodo de la IA

Elige **3M** (el predeterminado), **6M**, **1A** o **Personalizado** (días, semanas, meses o años), con fin en la fecha de exportación. Si LibreFolio tiene menos historial, la exportación lo marca como parcial: nunca inventa precios ni usa precios futuros.

### ❓ Paso 5: Haz tu pregunta (solo análisis)

Con **Solicitar análisis**, el campo **Tu pregunta** es opcional. Haz tu propia pregunta («¿por qué cayó mi cartera en marzo?»), o añade contexto que la IA debería conocer: un presupuesto mensual, una asignación objetivo, lo que te preocupa. El prompt indica a la IA que tu pregunta dirige y acota su tarea, y que no puede cambiar las reglas que establece el prompt. Si lo dejas vacío, el análisis responde a sus propias preguntas predeterminadas.

El campo no se muestra con **Exportar datos**: en ese caso, escribe tu pregunta en el chat cuando pegues.

### 📋 Paso 6: Copia

Selecciona **Copiar exportación IA**. Mientras se muestra **Preparando la exportación…**, una barra de progreso recorre tres pasos: *Calculando los datos en el servidor…*, *Redactando el texto…* y *Copiando al portapapeles…*. Después, un mensaje confirma la copia con su tamaño estimado.

El servidor prepara una sola exportación a la vez: si se piden varias a la vez, la tuya espera su turno. Pasados unos 15 segundos, el panel dice que está tardando más de lo habitual; la página espera hasta 90 segundos. Cerrar el panel deja libre tu puesto.

??? warning "📏 Prompt grande — cuando el texto es largo"

    El panel muestra primero el **Tamaño final del prompt** con una advertencia. Elige **Usar Compacto** para obtener un texto más corto (no se muestra cuando el nivel Compacto está seleccionado), o **Copiar de todos modos**: con esa misma configuración, se copiará sin preguntar durante un tiempo.

??? note "📋 Copiar el texto listo — cuando el navegador no copió"

    Si la ventana de LibreFolio no estaba activa cuando el texto estuvo listo, el navegador se niega a copiarlo y un mensaje lo indica. Selecciona **Copiar el texto listo** en el panel: copia el texto ya preparado, sin prepararlo de nuevo.

LibreFolio recuerda tus últimas elecciones en cada página durante unos minutos; cerrar sesión las restablece.

### ⚠️ El aviso de aceptación {: #acceptance-notice }

Algunos análisis piden a la IA sugerencias financieras: hoy, **Régimen de mercado y gestión del riesgo** en el Panel. Antes de que LibreFolio prepare uno de ellos, un **Aviso** te pide que aceptes. Indica que el prompt pedirá al asistente de IA que elijas sugerencias financieras y le dará los datos de tu cartera, que LibreFolio no es un asesor financiero y no puede comprobar lo que sugiere la IA, y que usas el prompt bajo tu propio criterio.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="ai-export" data-name="acceptance-notice" alt="Aviso de aceptación de la exportación IA"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Acepto, copiar la exportación IA** prepara la exportación y la copia.
- **Cancelar** (o Escape) no prepara nada y deja el panel abierto.
- Tu aceptación no se recuerda: el aviso vuelve a aparecer cada vez que pulsas **Copiar exportación IA**. Lo que sigue a esa misma pulsación mientras el panel permanece abierto (**Usar Compacto**, **Copiar de todos modos**, **Copiar el texto listo**) no vuelve a preguntar.

---

## 🤖 Pégalo en tu asistente de IA

Copias texto plano: una cabecera breve (qué se exportó, la fecha, el periodo, la divisa y el nivel de detalle) y tus datos en tablas compactas. **Solicitar análisis** añade la tarea y cómo responder en torno a esos datos. Las instrucciones para la IA están en inglés, salvo las rutas y etiquetas de LibreFolio a las que pueda remitirte, escritas en el idioma de tu interfaz; la respuesta llega en tu idioma. Cada exportación incluye el [aviso legal](../settings/about/index.md#legal-notice) de LibreFolio cerca del final, también en inglés y sin sus enlaces. Solo le sigue un cierre breve: con **Exportar datos**, cómo responder; con **Solicitar análisis**, la línea que pide a la IA que responda en el idioma de tu interfaz de LibreFolio y, en los análisis con respuestas cortas, tu pregunta justo antes de esa línea.

1. Abre un chat nuevo en un asistente de IA al que confíes datos financieros.
2. Pega el texto y envíalo. Con **Solicitar análisis**, la tarea ya está incluida; con **Exportar datos**, añade tu pregunta al mismo mensaje, o envía los datos solos y pregunta cuando la IA confirme que los tiene.
3. Responde a las preguntas de la IA: se le indica que pregunte solo por lo que cambia el resultado (un presupuesto, un objetivo, tu situación fiscal) y que nunca lo adivine.

### 💬 Respuestas cortas y luego preguntas de seguimiento {: #short-answers }

La mayoría de los análisis piden una respuesta corta: los seis análisis del Panel y, en un bróker, **Rendimiento del bróker y factores impulsores del mercado** y **Estrategias de compensación de minusvalías**. El prompt pide a la IA que:

- responda en las primeras dos a cuatro frases y luego explique por qué en prosa continua, en torno a lo que impulsa la respuesta en lugar de tabla por tabla;
- mantenga la respuesta en unas 700 palabras como máximo (alrededor de una página), con una tabla como máximo, solo para comparar opciones;
- cuando la tarea pida una decisión, exponga su conclusión y nombre las dos alternativas más razonables en una línea cada una;
- te haga hasta tres preguntas, solo aquellas cuya respuesta cambiaría la conclusión (**Plan de inversión recurrente** y **Estrategias de compensación de minusvalías** pueden hacer hasta cinco);
- termine con tres a cinco preguntas de seguimiento que puedas hacer a continuación, una por línea, elegidas de lo que dejó fuera; tras una conclusión sobre una decisión, una línea indica que es una IA, no un asesor financiero, y que la decisión es tuya.

Para profundizar, haz una de esas preguntas de seguimiento en el mismo chat. **Revisión del bróker** y los análisis de Activo y FX mantienen una respuesta más larga en secciones fijas.

### 📌 Conviene saber

- Se indica a la IA que ya has visto las cifras en LibreFolio: no debe repetirlas y solo debe citar alguna como evidencia que respalda una conclusión.
- Con **Exportar datos** y los análisis que responden en secciones fijas, cuando tus datos no bastan, se pide a la IA que busque también en la web las últimas noticias y que indique en qué conclusiones se basa. Los análisis con respuestas cortas piden las búsquedas web que necesita su tarea: noticias fechadas, el nivel de volatilidad de un mercado, las normas fiscales de tu país.
- Los análisis **Rendimiento y factores impulsores del mercado**, **Estrategias de protección** y **Régimen de mercado y gestión del riesgo** necesitan un asistente que pueda buscar en la web; sin uno, se pide a la IA que lo indique en lugar de inventar fuentes.
- Distintos asistentes de IA pueden llegar a conclusiones diferentes a partir de la misma exportación. Las cifras son de LibreFolio y no cambian; el razonamiento y las fuentes que encuentra son del asistente.
- Los activos, brókeres, pares de divisas y lotes aparecen como códigos cortos (A1, B1, F1, L1) explicados en el texto; se pide a la IA que responda con los nombres reales.
- Un análisis puede sugerir otra exportación en **Datos adicionales de LibreFolio**, con dónde encontrarla. Si la IA la pide, copia también esa exportación y pégala en el mismo chat.
- Algunos análisis del Panel incluyen una sección **Calcúlalo en LibreFolio**: dónde encontrar la herramienta de LibreFolio que convierte el plan en órdenes, o el análisis que ejecutar a continuación. Consulta la [guía de la Cartera](portfolio.md#calculate-it-in-librefolio).

---

## 🔒 Privacidad {: #privacy }

- LibreFolio no envía la exportación a ningún sitio: solo la escribe en tu portapapeles.
- El texto contiene tus **cifras reales** y los nombres de tus brókeres y activos, incluso con el modo privacidad activado.
- Cada página exporta solo su propio ámbito:
    - **Panel**: los brókeres que posees con una participación superior al 0 %, cada uno según tu participación, acotados por el filtro de brókeres;
    - **Bróker**: solo ese bróker, considerado en su totalidad, tal como lo muestra la página del bróker;
    - **Activo** y **FX**: los brókeres que posees con una participación superior al 0 %, cada uno según tu participación; los brókeres que solo se comparten contigo se excluyen.
- **Con un filtro de brókeres** en el Panel, la exportación incluye solo los datos de los brókeres seleccionados. Aun así, el prompt empieza nombrando todos los brókeres que posees, los incluidos y los excluidos, y dice a la IA que sus totales se refieren solo a los incluidos: el filtro acota los datos, no oculta un nombre.
- Un asistente capaz de buscar en la web podría buscar los nombres de tus instrumentos y tus brókeres, y la región que infiere de tu divisa. En los análisis con respuestas cortas, el prompt le pide que no incluya en esas búsquedas tus cantidades, importes, efectivo o resultados, ni ningún dato de cuenta o personal, incluidos los que aparezcan en tu pregunta.
- Revisa el texto antes de pegarlo en cualquier sitio; aparece un recordatorio después de cada copia.

---

## 🛠️ Cuando algo va mal

- **La exportación IA aparece en gris**: la página aún se está cargando o, en el Panel, no posees ningún bróker con una participación superior al 0 %.
- *Esta selección no se aplica a los datos actuales.*: elige otro análisis.
  **Revisión de la posición** requiere una posición en el activo; **Impacto de la exposición a FX** requiere efectivo o una posición vinculada al par.
- *Esta exportación leería demasiados días de precios. Elige un periodo más corto.*: acorta el periodo de
  la IA (Paso 4).
- *No tienes ningún bróker: esta selección lee tus posiciones y tu efectivo, y no se incluyen los que estén en brókeres compartidos contigo.*: en una página de Activo o FX, elige una exportación que lea solo datos de mercado, como el historial de mercado.
- *La exportación ha tardado demasiado: puede haber otras exportaciones en curso. Inténtalo de nuevo en un minuto.*: la respuesta no llegó a tiempo. Si ocurre en cada exportación, quizá un proxy situado delante de LibreFolio cierra la conexión demasiado pronto: consulta [Tu proxy, paso a paso](../../admin/connection_proxy/per_proxy.md).
- Un mensaje que termina en *Actualiza y vuelve a intentarlo.*: recarga la página.
- *El acceso al portapapeles no está disponible. Comprueba los permisos del navegador.*: permite el acceso al portapapeles para LibreFolio en tu navegador.
- *El texto está listo, pero el navegador no lo copió…*: selecciona **Copiar el texto listo**.

---

## 🔗 Relacionado

- 🛠️ **[Cómo funciona la exportación IA](../../developer/architecture/patterns/ai_export_snapshot.md)** — para desarrolladores
