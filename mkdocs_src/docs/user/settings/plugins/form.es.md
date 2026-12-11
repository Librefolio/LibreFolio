# 🧾 Un plugin, un formulario {: #form }

Cada plugin tiene su propio formulario: su icono y su nombre (una pieza de puzle cuando el plugin no tiene icono), una [insignia](status.md#configured) que indica si puede funcionar y, después, su configuración. Cada ajuste muestra su nombre, un **\*** rojo cuando es obligatorio, de quién es —**Personal** o **Toda la instancia**— y qué hace.

- Cambia lo que necesites y luego haz clic en **Guardar** al final del formulario de ese plugin: cada plugin se guarda por separado. **Descartar** descarta los cambios que no hayas guardado.
- **Guardar** conserva todos los cambios del plugin, o ninguno: cuando uno se rechaza, no se guarda nada, y el ajuste problemático indica por qué.
- Antes de guardar, LibreFolio comprueba lo que has escrito según las reglas del plugin —un número, un número entero, un mínimo o un máximo, una longitud, una de las opciones— e indica bajo el ajuste qué está mal, por ejemplo, *Al menos 8 caracteres*. **Guardar** permanece deshabilitado hasta que se corrija.
- Un cambio guardado se muestra en el propio ajuste, sin ningún mensaje. Un plugin cuya configuración no puedes cambiar no tiene botones.

??? note "💬 Cuando un guardado no se completa"

    | Mensaje | Qué ocurrió |
    |---|---|
    | *No se guardó nada: revisa la configuración a continuación.* | Se rechazó un ajuste. Debajo: *El valor no es válido para este ajuste.*, *Solo un administrador puede cambiar este ajuste.*, *Una variable del servidor lo establece: no se puede cambiar aquí.* o *Este ajuste ya no existe: recarga la página.* |
    | *Esta configuración ha cambiado mientras tanto: se ha recargado; vuelve a guardar.* | Alguien guardó la misma configuración en el mismo momento: no se guardó nada de lo tuyo. Revisa los valores mostrados y vuelve a guardar. |
    | *Los secretos no se pueden guardar: no se puede usar la clave de esta instancia (consulta las comprobaciones de configuración).* | No se guardó nada: no se puede cifrar un secreto. Un administrador encuentra la causa en las [comprobaciones de inicio](../../../admin/configuration_security/startup_checks.md#startup-checks). |
    | *No se pudo guardar la configuración.* | No hay respuesta del servidor: inténtalo de nuevo. |

---

## ↩️ Volver al valor predeterminado {: #use-the-default }

Una vez que hayas guardado un valor propio en un ajuste que puedes cambiar, aparece **Usar el valor predeterminado** debajo. Elimina el valor guardado cuando haces clic en **Guardar**, y el ajuste vuelve al valor predeterminado del plugin: *El valor guardado se eliminará cuando guardes: se aplica el valor predeterminado.*, con **Deshacer**. Vaciar un campo de texto que muestra un valor guardado hace lo mismo. Un secreto no tiene valor predeterminado: **Borrar** lo elimina ([Secretos](secrets.md#secrets)).
