# 🧺 Editar varios activos a la vez {: #bulk-edit }

Para dar el mismo tipo, estado o enlace a todo un grupo de activos, selecciónalos en lugar de abrir uno por uno.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="bulk-edit-modal" alt="La ventana Editar seleccionados abierta sobre la tabla de Activos, con varios activos marcados"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

1. En la página **Activos**, cambia a la vista de **tabla** y marca los activos. Pueden estar en cualquiera de las tres tablas (los tuyos, los de otros usuarios y los que sigues); la selección los suma. La vista de tarjetas no tiene selección.
2. En la barra de selección de la parte inferior de la pantalla, haz clic en **Editar seleccionados (N)** (en una pantalla estrecha, solo **Editar**).
3. Se abre la ventana **Editar N activos** en el paso **Campos**.

---

## 🧩 Paso 1: Campos {: #bulk-edit-fields }

Cada campo empieza en **Dejar como está** e indica lo que tienen ahora los activos seleccionados, con recuentos: los tipos como insignias (*ETF ×3*, *Equity ETF ×1*…), **Activo** e **Referencia** como *Sí ×4* y *No ×1*, y cuántos tienen un icono.

| Zona | Campos |
|---|---|
| **Detalles y clasificación** | **Icono** (haz clic en el círculo para elegir uno), **URL de Usuario** y **Tipo**, el mismo menú que en [el formulario del activo](index.md#choosing-the-asset-type) |
| **Precio y estado** | **Unidades por precio unitario** (un número entero a partir de 1), **Activo** e **Referencia** (**Dejar como está**, **Sí**, **No**) |

Un campo que tocas recibe una etiqueta **modificado** y una línea que indica para cuántos activos cambia (*Cambia para 4 de 5 · 1 ya lo tienen*). Su **Deshacer** lo devuelve a **Dejar como está**; **Deshacer Todo**, en la barra de título, lo hace para todos los campos.

El valor que eliges es el mismo para todos los activos, y **solo se envía lo que cambia**: un activo que ya lo tiene queda fuera. **Continuar al resumen** se activa en cuanto al menos un activo vaya a cambiar.

??? info "Quitar un icono o un enlace"

    Una **URL de Usuario** vacía, o ningún icono elegido, significa **Dejar como está**. Para quitar un icono o un enlace a los activos que lo tienen, usa **Quitar el icono** o **Quitar la URL**. Elegir un icono revierte una eliminación de icono; para un enlace, pulsa el botón otra vez o usa **Deshacer**.

??? info "Lo que no está en esta ventana"

    El nombre, la divisa, los identificadores, el proveedor, la descripción y la distribución sectorial y geográfica: usa [el formulario propio del activo](edit.md).

## ⚡ Validar ahora {: #bulk-edit-validate }

**⚡ Validar ahora** es opcional: pregunta a LibreFolio qué ocurriría, sin guardar nada. La respuesta aparece en la parte superior de la ventana; cuando no hay nada que informar, no aparece nada.

- 🟥 Los **bloqueos** impiden guardar. El único bloqueo es **«Índice» no admite transacciones**, con los activos que las tienen. El campo recibe una etiqueta **bloqueado**.
- 🟧 Los **avisos** nunca impiden guardar. El único aviso es un **cambio de familia**, por ejemplo crowdfunding → ETF: permitido, pero poco habitual.

Cada banner ofrece **Quitar de la edición**, que saca esos activos de este cambio. Un aviso también ofrece **Está bien así**, que lo cierra. Cambiar cualquier campo, o los activos, descarta la respuesta.

## 📋 Paso 2: Resumen {: #bulk-edit-summary }

**Continuar al resumen** ejecuta la misma comprobación por sí solo y muestra lo que va a cambiar: cuántos activos, cuántos por campo, y una tabla con una fila por activo, **antes → después**. Un aviso aún abierto pone su fila en ámbar; un bloqueo, en rojo, y desactiva **Guardar**. En un teléfono cada activo es una tarjeta.

1. Lee el resumen. **Atrás** vuelve a los campos tal como los dejaste.
2. Haz clic en **Guardar N activos**: todo se envía de una vez y el guardado es **todo o nada**.

!!! example "Un guardado que se detiene"

    Guardas 5 activos, pero uno se eliminó mientras tanto. **No se guarda nada**: un banner rojo dice *no se cambió ningún activo* y nombra ese activo. Quítalo de la edición y guarda los otros 4.

Tras un guardado correcto, un mensaje indica cuántos activos y campos se actualizaron, y la lista se recarga. La ventana permanece abierta en el resumen con un **✓ Guardado** en verde, y tu selección se mantiene, así que puedes ir **Atrás** y cambiar los mismos activos otra vez. Cerrar la ventana sin guardar no cambia nada y conserva tu selección.

---

## 🔗 Relacionado

- 🛠️ **[Editar un activo](edit.md)** — los campos que esta ventana no tiene
- 🗂️ **[Elegir el tipo de activo](index.md#choosing-the-asset-type)** — el menú de tipos
