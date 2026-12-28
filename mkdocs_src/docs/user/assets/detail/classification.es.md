# 🗂️ Clasificación

La pestaña **Perfil** de la página del activo se abre con la distribución **sectorial** y **geográfica** del activo, cuando estos datos están en el perfil del activo (establecidos a mano o leídos por sus enriquecedores). Debajo aparecen la descripción, las cifras clave y los detalles: toda la pestaña se explica en [Perfil](profile/index.md). El reloj 🕘 que hay junto al título de cada gráfico —y también junto al de la descripción— abre su [historial](profile/changes.md#data-history): cada cambio de esos datos, con quién lo hizo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-classification" alt="Panel de clasificación del activo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 📊 Distribución sectorial

Un **gráfico circular** que muestra el desglose por sector industrial (p. ej., Tecnología 35 %, Salud 20 %, Finanzas 15 %...). Esto es especialmente útil para los ETF y los fondos diversificados, para entender la asignación sectorial subyacente.

## 🌍 Distribución geográfica

### Mapa mundial

Un **mapa mundial interactivo** con los países coloreados según su peso de asignación. Pasa el cursor sobre un país para ver su porcentaje. La geografía se muestra solo como este mapa, sin un gráfico circular aparte; los países sin datos aparecen rayados.

---

## 🛠️ Cómo usarlo

1. Abre la pestaña **Perfil**, entre **Resumen** y **Riesgo y escenarios**
2. La clasificación está en la parte superior, con la fecha de sus datos («datos a fecha de …», o «desde …» cuando la fuente no la indica)
3. Cuando la composición cambió en el periodo elegido en la parte superior de la página, elige otra fecha para ver la composición de ese día; cada fecha de la fuente («datos a fecha de …») aparece una sola vez, con su última lectura
4. Pasa el cursor sobre las porciones del gráfico circular o las regiones del mapa para ver los detalles

---

## ⚙️ Configuración de la clasificación

Los datos de clasificación forman parte del perfil del activo y pueden establecerse de dos maneras:

1. **Desde sus fuentes**: los [enriquecedores](profile/enrichers.md) del activo (justETF, Yahoo Finance, Borsa Italiana…) leen los datos sectoriales y geográficos y rellenan el perfil. Los releen cada semana, y **[Realinear](profile/realign.md)** los lee ahora. Un activo sin enriquecedores muestra en su lugar el recuadro **[Ningún enriquecedor configurado](profile/realign.md#no-enricher)**
2. **A mano**: **Editar los datos** en la pestaña **Perfil**, o la fila **Datos del perfil** del formulario del activo (✏️), abre la ventana **Datos del perfil**, donde cada distribución tiene su propio editor

---

## 🔗 Relacionado

- 👤 **[Perfil](profile/index.md)** — Toda la pestaña Perfil: enriquecedores, Actualizar, últimos cambios e historial
- ➕ **[Crear y editar](../create-edit/profile-data.md)** — Establece a mano la descripción, los sectores y los países
