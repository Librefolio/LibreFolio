# 🖱️ Hacer una copia de seguridad desde Configuración › Administración › Copia de seguridad {: #settings-backup }

La tarjeta **Hacer una copia de seguridad de la instancia** crea el archivo en el servidor y se lo entrega a tu navegador. Solo los administradores tienen la pestaña **Copia de seguridad**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="backup-create" alt="Configuración, Administración, pestaña Copia de seguridad: la tarjeta Hacer una copia de seguridad de la instancia con los tipos Sin cifrar y Segura y el botón Crear copia de seguridad" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ⬇️ Hacerla {: #make-it }

1. Abre **Configuración › Administración › Copia de seguridad**, sección **Hacer una copia de seguridad de la instancia**.
2. Elige el tipo: **Sin cifrar** (predeterminado), un simple `.zip` que cualquiera que tenga el archivo puede leer; o **Segura**, un `.lfbk` que solo tu contraseña abre y que también incluye las claves de los proveedores de datos ([Copias de seguridad seguras](secure.md#secure)).
3. Para una copia de seguridad segura, escribe la contraseña en **Contraseña de la copia de seguridad** y de nuevo en **Repite la contraseña**. El medidor bajo el primer campo enumera mientras escribes las reglas de la contraseña de una cuenta; **Crear copia de seguridad** permanece desactivado mientras los dos campos no coincidan.
4. Pulsa **Crear copia de seguridad**. Los campos de contraseña se vacían de inmediato y la tarjeta sigue la copia de seguridad fase por fase.
5. Cuando aparezca **Copia de seguridad lista**, pulsa **Descargar**.

El navegador guarda `librefolio-backup-20261015-121500.zip` (fecha y hora de inicio, en UTC), o `.lfbk` para una copia de seguridad segura.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="backup-ready" alt="Configuración, pestaña Copia de seguridad en Copia de seguridad lista: el nombre del archivo, su tamaño y fecha, con los botones Descargar y Eliminar del servidor" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- 🔑 **Guarda la contraseña de una copia de seguridad segura** en un gestor de contraseñas, aparte del archivo: LibreFolio no conserva ninguna copia y, sin ella, nadie abre el archivo, tú incluido.
- 💾 Una copia se queda en el servidor, en [Copias de seguridad conservadas en el servidor](kept.md#kept-backups), hasta que la elimines o la [limpieza automática](kept.md#backup-cleanup) la borre: descárgala también desde allí más tarde. **Eliminar del servidor** la borra de inmediato; **Crear una nueva copia de seguridad** inicia otra.
- 💽 Una copia en el mismo disco que los datos no es una copia de seguridad real: guárdala en otro lugar ([Mantener copias fuera del servidor](off_server.md#keep-copies)).

---

## ⚠️ Advertencias y una copia de seguridad ya en curso {: #warnings }

- ⚠️ **Copia completada, con avisos**: la base de datos tiene referencias rotas y se archivó tal como está; o algunos archivos quedaron fuera; o, en una copia de seguridad segura, la clave de instancia no se pudo usar ([Crear una copia de seguridad segura](../backup_moving.md#secure-problems)). El archivo se escribe igualmente: lee las advertencias antes de confiar en él.
- 🩺 **La base de datos no superó la comprobación de integridad**, tres copias de tres: algo está dañado en la base de datos. Esta copia de seguridad no se conserva en el servidor, así que nunca ocupa el lugar de una sana. Descárgala en el plazo de una hora, antes de que LibreFolio se reinicie: puede contener tus datos más recientes. Qué hacer entonces: [Una base de datos dañada](damaged_database.md#damaged-database).
- 🚦 **Hay otra copia de seguridad en curso**, desde la aplicación o la línea de comandos: la tarjeta lo indica; vuelve a intentarlo cuando termine.

??? info "🔄 Qué hace la tarjeta con una copia de seguridad ya en curso"

    | Copia de seguridad en curso | La tarjeta |
    | --- | --- |
    | Sin cifrar, iniciada desde esta u otra pestaña de la aplicación, cuya respuesta nunca llegó (se cayó la conexión al inicio) | No se pierde: la siguiente vez que pulses **Crear copia de seguridad**, la encuentra, la sigue y ofrece su descarga |
    | Segura, no iniciada desde esta pestaña | Nunca se sigue: solo su contraseña abre el archivo. La tarjeta indica que hay otra copia de seguridad en curso |
    | Cualquiera, mientras la tarjeta ya ofrece un archivo | Sigue ofreciendo el suyo y solo indica que hay otra copia de seguridad en curso |
    | Iniciada desde la línea de comandos | No se sigue: su archivo va a otro lugar |

    La tarjeta nunca dice qué copia de seguridad está en curso: la consola del navegador sí lo hace (id y origen).

---

<nav class="lf-step-nav" markdown>
[← Resumen](index.md){ .lf-step-nav__prev }
[2. Comprobar una copia de seguridad →](check.md){ .lf-step-nav__next }
</nav>
