# 🧺 Editar varios activos a la vez {: #bulk-edit }

Para dar el mismo tipo, estado o enlace a todo un grupo de activos, selecciónalos en lugar de abrir cada uno.

1. En la página **Activos**, cambia a la vista de **tabla** y marca los activos. Pueden estar en cualquiera de
   las tres tablas (los tuyos, los de otros usuarios y los seguidos); la selección los suma. La vista de tarjetas
   no tiene selección.
2. En la barra de selección que aparece en la parte inferior de la pantalla (permanece ahí mientras haya filas seleccionadas, también después de guardar), haz clic en **Editar seleccionados (N)** (en una pantalla estrecha el botón solo dice **Editar**). La ventana **Editar N activos**
   se abre en el paso **Campos**.

## 🧩 Paso 1: Campos {: #bulk-edit-fields }

Cada campo empieza en **Dejar como está** e indica lo que tienen ahora los activos seleccionados, con recuentos: los
tipos como insignias (*ETF ×3*, *ETF de renta variable ×1*…, los tres primeros y **+N** cuando hay más de
cuatro), las unidades, **Activo** e **Índice de referencia** como *Sí ×4* y *No ×1*, cuántos activos tienen un
icono y cuántos enlaces diferentes. Los campos están en dos zonas:

- **Detalles y clasificación**: **Icono** (haz clic en el círculo para elegir uno), **URL del usuario** y **Tipo**, el mismo menú que en [el formulario del activo](index.md#choosing-the-asset-type).
- **Precio y estado**: **Unidades por precio unitario** (un número entero desde 1), **Activo** e
  **Índice de referencia** (los dos últimos) con tres opciones: **Dejar como está**, **Sí**, **No**.

Un campo que tocas recibe una etiqueta **modificado**, una línea que indica para cuántos activos cambia
(*Cambios para 4 de 5 · 1 ya lo tiene*) y su propio **Deshacer**, que lo devuelve a **Dejar como
está**; **Deshacer todo**, en la barra de título, lo hace para todos los campos. El valor que eliges es el mismo para
todos los activos, y **solo se envía lo que cambia**: un activo que ya lo tiene queda fuera.

!!! note "Quitar un icono o un enlace"

    Una **URL del usuario** vacía, o ningún icono elegido, significa **Dejar como está**. Para quitar un icono o un enlace
    a los activos que lo tienen, usa **Quitar icono** o **Quitar URL**: un activo que no lo tiene se deja como está, y el resumen
    solo enumera los activos que cambian. Elegir un icono deshace una eliminación de icono; para un enlace, pulsa el botón
    otra vez (el campo está desactivado mientras tanto) o usa **Deshacer**. El nombre, la divisa, los identificadores y el proveedor
    no están en esta ventana, ni tampoco la descripción y las distribuciones sectoriales y por país: usa el
    [formulario propio del activo](edit.md).

**Continuar al resumen** se activa en cuanto al menos un activo vaya a cambiar. Un valor de unidades que no sea un
número entero desde 1 muestra un error y lo mantiene desactivado.

## ⚡ Validar ahora {: #bulk-edit-validate }

**⚡ Validar ahora** es opcional: pregunta a LibreFolio qué ocurriría, sin guardar nada, y muestra la respuesta en la
parte superior de la ventana. Cuando no encuentra nada, no aparece nada.

- 🟥 **Los bloqueos** van primero. El que existe hoy: **"Índice" no acepta transacciones**, con los activos que las tienen y cuántas. El campo recibe una etiqueta **bloqueado**. Mientras haya un bloqueo, no se puede guardar nada.
- 🟧 **Las advertencias** nunca impiden el guardado. La que existe hoy es un **cambio de familia**, por ejemplo crowdfunding → ETF: está permitido, pero es poco habitual. Un activo que está bloqueado tampoco recibe una advertencia.

Cada aviso ofrece **Quitar de la edición**, que saca esos activos de este cambio (sus etiquetas se quedan en la lista,
tachadas, y la tabla detrás de la ventana no se toca), y una advertencia ofrece además **Está bien**, que la cierra
definitivamente. Cambiar cualquier campo, o los activos, descarta la respuesta, porque se refería a otra cosa.

## 📋 Paso 2: Resumen {: #bulk-edit-summary }

**Continuar al resumen** ejecuta la misma comprobación por sí solo y muestra qué cambiará: cuántos activos
cambian, cuántos por campo, y una tabla, una fila por activo, **antes → después**, con *ya …* donde el activo ya
tiene el valor. Una advertencia aún abierta pone su fila en ámbar; un bloqueo, en rojo, y desactiva **Guardar**. En
un teléfono, cada activo es una tarjeta en lugar de una fila de tabla.

**Atrás** vuelve a los campos tal como los dejaste. **Guardar N activos** envía todo a la vez, y el guardado es
**todo o nada**:

- Si todos los activos pasan, un mensaje indica cuántos activos y qué campos se actualizaron, y la lista se recarga.
  La ventana permanece abierta en el resumen con un **✓ Guardado** verde junto a los botones (**Cancelar** pasa a ser
  **Cerrar**) y tu selección se mantiene, así que puedes ir **Atrás** y cambiar los mismos activos otra vez; la
  comprobación desaparece en cuanto lo hagas.
- Si uno no pasa (por ejemplo, porque se eliminó mientras tanto), **no se guarda nada**: el resumen se queda,
  un aviso rojo dice *no se cambió ningún activo* y nombra el que lo impidió. Sácalo de la edición y guarda el resto, o vuelve atrás.

Cerrar la ventana sin guardar no cambia nada y mantiene tu selección.
