# 🤝 Compartir un bróker

Comparte un bróker con las personas que lo necesitan: una pareja, un familiar, un asesor o un contable. Cada persona recibe un **rol**, que determina lo que puede hacer, y cada propietario recibe una **participación de propiedad**, que determina qué parte de la cuenta se considera suya.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="sharing-modal" alt="Modal para compartir un bróker" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ➕ Compartir un bróker

Abre el panel de uso compartido con el botón de compartir de la tarjeta del bróker, o con **Compartir bróker** en la barra de herramientas del bróker (abre la pestaña **Información**). Solo un propietario puede modificarlo; todos los demás lo ven en modo de solo lectura.

1. Haz clic en **+** (**Añadir usuario**) y busca a la persona **por nombre de usuario**.
2. Elige el **Rol** y, para un propietario, el **% de propiedad**. Después, haz clic en **Añadir usuario**.
3. Haz clic en **Guardar configuración**. Los cambios no se aplican hasta que lo hagas: hasta entonces, el icono **Deshacer cambios** (una flecha en sentido antihorario, que aparece cuando hay algo que deshacer) restaura la lista a su estado anterior.

??? note "✏️ Cambiar o quitar a alguien — y cuándo se rechaza un guardado"

    Haz clic en la etiqueta de una persona para cambiar su **Rol** o su **% de propiedad**, o para **Quitar acceso**; haz clic en **Confirmar** y después en **Guardar configuración**.

    Un guardado se rechaza si dejaría el bróker **sin propietario** —por lo que el último propietario no se puede eliminar ni degradar— o si las participaciones suman **más del 100%** (el panel advierte: *La propiedad total supera el 100%*).

    Cambios sin guardar: el diálogo abierto desde la lista de brókers pide confirmación antes de cerrarse, pero en la pestaña **Información**, cambiar a otra pestaña los descarta.

---

## 🛡️ Qué puede hacer cada rol

| Qué puedes hacer | Lector | Editor | Propietario |
|:--|:--:|:--:|:--:|
| Ver el bróker, sus transacciones, informes y gráficos | ✅ | ✅ | ✅ |
| Añadir, editar e importar transacciones; subir y eliminar archivos de informes | ❌ | ✅ | ✅ |
| Editar la configuración del bróker | ❌ | ✅ | ✅ |
| Gestionar quién tiene acceso | ❌ | ❌ | ✅ |
| Eliminar el bróker | ❌ | ❌ | ✅ |

- 👁️ **Lector** — solo lectura, para un contable o familiares que solo necesitan consultar.
- ✏️ **Editor** — se encarga del trabajo diario, pero no puede compartir ni eliminar el bróker.
- 👑 **Propietario** — control total; un bróker puede tener varios propietarios.

---

## 📊 Participación de propiedad

Cada propietario tiene una **participación** del 0% al 100%: la parte de la cuenta que le corresponde. Los lectores y los editores siempre tienen el 0%. Las participaciones pueden sumar menos del 100% —por ejemplo, cuando un copropietario no usa LibreFolio—, pero nunca más; el panel muestra los totales **Asignado** y **Disponible** mientras editas.

La participación determina qué se incluye en tus cifras:

- El **panel** solo cuenta los brókers que **posees** con una participación superior al 0%, y escala sus importes según tu participación: con el 50%, ves la mitad del valor, los ingresos y el P&L del bróker.
- La pestaña **Riesgo** del panel cubre los mismos brókers: aquellos que posees con una participación superior al 0% (consulta [Pestaña Riesgo](../dashboard/index.md#risk-tab)).
- Los brókers en los que eres lector o editor, o que posees con el 0%, no aparecen en tu panel. La página propia de cada bróker los muestra, y muestra el bróker **completo** (100%) a todos los roles, incluido un propietario con una participación menor.

---

## 💡 Configuraciones habituales

| Quién | Configuración | Qué ve |
|:--|:--|:--|
| Cónyuge o pareja | Dos propietarios, 50% cada uno | Cada uno ve la mitad de la cuenta en su propio panel |
| Copropietario sin cuenta de LibreFolio | Tú como propietario, 50% | Tu mitad; el otro 50% queda sin asignar |
| Asesor financiero o contable | Lector | El bróker completo en su página, nada en su panel |
| Familiar que registra operaciones | Editor | Añade e importa transacciones, pero no puede compartir ni eliminar el bróker |

---

## 🚪 Salir de un bróker o reducir tu acceso

No necesitas que un propietario intervenga para salir. En **Tu acceso**, dentro del panel de uso compartido, tras confirmar:

- **Salir del bróker** elimina tu acceso de inmediato y el bróker desaparece de tus listas;
- **Cambiar a lector** (solo editores) implica renunciar a la edición; un propietario puede volver a hacerte editor.

!!! danger "Último propietario: salir elimina el bróker"

    Si eres el **único propietario** que queda, el botón cambia a **Salir y eliminar el bróker**: salir *elimina permanentemente el bróker junto con todas sus transacciones y archivos de informes importados*. Esto no se puede deshacer. Para conservar el bróker, nombra primero propietario a otro usuario y luego sal.

Eliminar tu cuenta sigue la misma regla — consulta [Perfil](../settings/profile/index.md).

Para obtener acceso al bróker de otra persona, pídeselo a uno de sus propietarios. Los brókers que no puedes abrir aparecen en **Otros brókers existentes** en la página [Brókers](index.md), y su botón de compartir muestra quién tiene acceso. Todos los usuarios que han iniciado sesión en esta instancia de LibreFolio pueden ver quién tiene acceso a cualquier bróker, de modo que las personas que comparten una instancia pueden encontrarse entre sí.
