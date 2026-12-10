# 🗺️ Configura la descripción, los sectores y los países {: #set-sector-and-country-distributions }

La descripción y los desgloses sectoriales y geográficos forman parte del **perfil** del activo. Los
enriquecedores del activo los rellenan cuando pueden; para otros activos, configúralos tú mismo. Los desgloses
alimentan los gráficos de asignación del panel y la exportación IA. Para elegir los enriquecedores (el botón
**Enriquecedores** junto a **Preguntar al proveedor**) y para el resto del perfil, consulta [Perfil](../detail/profile/index.md).

- **La descripción** es el campo **Descripción** del formulario del activo. Lo que escribes ahí se guarda con el
  activo, como un cambio en su perfil.
- **Los sectores y los países** están en la ventana **Datos del perfil**:
    - en el formulario del activo, haz clic en la fila **Datos del perfil**, bajo la descripción. La ventana se abre sobre el formulario;
      **Conservar los cambios** devuelve tus cambios al formulario, que los guarda con el activo,
      y la fila los cuenta hasta entonces;
    - en la página del activo, haz clic en **Editar datos** en la pestaña **Perfil**. Allí **Guardar todo** los guarda
      de una vez.

En la ventana, **Distribución sectorial** y **Distribución geográfica** muestran cada una una fila por sector
o país, con su peso en porcentaje.

<div class="lf-screenshot-carousel" data-carousel="carousel-assets-distribution-editors" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="distribution-editor-sector" data-title="🏭 Distribución sectorial" alt="Editor de distribución sectorial en la ventana Datos del perfil">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="distribution-editor-geographic" data-title="🌍 Distribución geográfica" alt="Editor de distribución geográfica en la ventana Datos del perfil">
</div>

- **Añadir sector** / **Añadir país** añade una fila: elige la entrada y luego escribe su peso.
- El **Total** se vuelve verde al 100 %, ámbar cuando falta algo y rojo cuando te pasas.
- **Cuadrar al 100 %**, una acción de fila, traslada toda la diferencia a esa fila. Marca varias filas y la
  barra de la fila de título de la sección ofrece **Cuadrar** con su número: reparte la diferencia entre ellas, en proporción
  a sus pesos. Con un total del 100 % no hay diferencia y no aparece.
  **Eliminar** en la misma barra quita las filas marcadas, después de preguntar.
- **Quitar** elimina una fila, **Preguntar a la fuente** obtiene el desglose de los enriquecedores e **Importar CSV**
  carga uno desde un archivo. Quitar la última fila borra el desglose al guardar.

## 📥 Importar una distribución desde CSV {: #importing-a-distribution-csv }

**Importar CSV** espera una cabecera `name,weight`, y luego una fila por país o sector, con los pesos en porcentaje:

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
