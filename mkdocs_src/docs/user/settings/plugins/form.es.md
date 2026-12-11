# 🧾 Un plugin, un formulario {: #form }

Cada plugin tiene su propio formulario, que se guarda por separado: cambia lo que necesites y luego haz clic en
**Guardar** al final de ese formulario.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugin-group-coingecko"
         alt="El formulario de la cuenta de CoinGecko: su icono y su nombre, una insignia Por configurar, un campo Clave de API marcado como obligatorio y Toda la instancia, una lista Plan en Demo (gratis), el bloque Llamadas con cinco casillas y los botones Descartar y Guardar">
</div>

Junto a su nombre, la [insignia](status.md) indica si el plugin puede funcionar. Cada ajuste indica si es obligatorio
(un **\*** rojo) y [de quién es](personal-and-instance.md), **Personal** o **Toda la instancia**; un plugin sin icono
muestra una pieza de puzle.

---

## 💾 Guardar o descartar {: #save }

- **Guardar** conserva todos los cambios del plugin, o ninguno: cuando uno se rechaza, no se guarda nada, y el ajuste problemático indica por qué.
- **Descartar** descarta los cambios que no hayas guardado.
- Antes de guardar, LibreFolio comprueba cada valor según las reglas del plugin (un número, un mínimo, una longitud, una de las opciones) e indica bajo el ajuste qué está mal, por ejemplo, *Al menos 8 caracteres*. **Guardar** permanece deshabilitado hasta que se corrija.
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

Una vez que hayas guardado un valor propio, aparece **Usar el valor predeterminado** bajo el ajuste:

1. Haz clic en **Usar el valor predeterminado**. El ajuste dice *El valor guardado se eliminará cuando guardes: se aplica el valor predeterminado.*; **Deshacer** conserva tu valor.
2. Haz clic en **Guardar**: se elimina el valor guardado y se aplica el valor predeterminado del plugin.

Vaciar un campo de texto que muestra un valor guardado hace lo mismo. Un secreto no tiene valor predeterminado: **Borrar** lo elimina ([Secretos](secrets.md)).

---

## 🔗 Relacionado {: #related }

- 🧩 **[Configuración de plugins](index.md)** — La pestaña, su menú y su búsqueda
- 🚦 **[Configurado o por configurar](status.md)** — La insignia, y qué dice un ajuste con un problema
