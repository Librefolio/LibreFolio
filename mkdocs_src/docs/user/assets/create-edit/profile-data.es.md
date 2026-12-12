# 🗺️ Configura la descripción, los sectores y los países {: #set-sector-and-country-distributions }

La descripción y los desgloses sectoriales y geográficos forman parte del **perfil** del activo. Los
enriquecedores del activo los rellenan cuando pueden; para otros activos, configúralos tú mismo. Los desgloses
alimentan los gráficos de asignación del panel y la exportación IA.

Para elegir los enriquecedores (el botón **Enriquecedores** junto a **Preguntar al proveedor**) y para el resto del
perfil, consulta [Perfil](../detail/profile/index.md).

---

## ✏️ Dónde editarlos

- **La descripción** es el campo **Descripción** del formulario del activo. Se guarda con el activo.
- **Los sectores y los países** están en la ventana **Datos del perfil**, que se abre desde dos sitios:
    - en el formulario del activo, la fila **Datos del perfil**, bajo la descripción. **Conservar los cambios**
      devuelve tus cambios al formulario, que los guarda con el activo;
    - en la página del activo, **Editar datos** en la pestaña **Perfil**. Allí **Guardar todo** los guarda de una vez.

<div class="lf-screenshot-carousel" data-carousel="carousel-assets-distribution-editors" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="distribution-editor-sector" data-title="🏭 Distribución sectorial" alt="Editor de distribución sectorial en la ventana Datos del perfil">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="distribution-editor-geographic" data-title="🌍 Distribución geográfica" alt="Editor de distribución geográfica en la ventana Datos del perfil">
</div>

## ⚖️ Rellenar un desglose

**Distribución sectorial** y **Distribución geográfica** muestran cada una una fila por sector o país, con su peso en
porcentaje.

1. **Añadir sector** / **Añadir país** añade una fila: elige la entrada y luego escribe su peso.
2. Vigila el **Total**: verde al 100 %, ámbar cuando falta algo y rojo cuando te pasas.
3. Cierra la diferencia con **Cuadrar al 100 %**, una acción de fila que traslada toda la diferencia a esa fila. O
   marca varias filas y haz clic en **Cuadrar** en la barra del título de la sección: reparte la diferencia entre
   ellas, en proporción a sus pesos.

**Quitar** elimina una fila, y **Eliminar** en la misma barra quita las filas marcadas, después de preguntar. Quitar
la última fila borra el desglose al guardar. **Preguntar a la fuente** obtiene el desglose de los enriquecedores.

!!! example "Cuadrar dos filas"

    USA 50 % y Europe 30 % suman 80 %. Marca ambas y haz clic en **Cuadrar**: los 20 puntos se reparten en
    proporción, así que USA pasa a 62,5 % y Europe a 37,5 %.

---

## 📥 Importar una distribución desde CSV {: #importing-a-distribution-csv }

**Importar CSV** carga un desglose desde un archivo con una cabecera `name,weight`, y luego una fila por país o
sector, con los pesos en porcentaje:

```csv
name,weight
USA,60
Italy,40
```

- **Los nombres** deben coincidir exactamente, ignorando mayúsculas y minúsculas y los espacios de alrededor. Países: un código ISO
  (`IT`, `ITA`) o el nombre en tu idioma. Sectores: la clave del sector (como `Government Bonds`)
  o el nombre en tu idioma.
- **Los pesos** van de `0` a `100` y deben sumar 100 (con un margen de 0,005 puntos); cada nombre aparece
  una vez.
- La importación es **todo o nada**: una fila incorrecta la bloquea. Cuando tiene éxito, **reemplaza** toda la
  distribución.

!!! warning "Comas decimales"

    El separador, `,` o `;`, se lee de la cabecera. Con `,`, la fila `Italy,12,5` se lee silenciosamente
    como `12`. Usa `;` en todo (`name;weight`, luego `Italy;12,5`), entrecomilla el valor
    (`Italy,"12,5"`) o escribe `Italy,12.5`.

---

## 🔗 Relacionado

- 👤 **[Perfil](../detail/profile/index.md)** — el perfil del activo y sus enriquecedores
- ➕ **[Crear y editar activos](index.md)** — el formulario del activo
