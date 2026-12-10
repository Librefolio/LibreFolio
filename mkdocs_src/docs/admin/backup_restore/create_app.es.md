# 🖱️ Desde Configuración › Administración › Copia de seguridad {: #settings-backup }

1. Abre **Configuración › Administración › Copia de seguridad** (solo los administradores tienen la pestaña), sección **Hacer una copia de seguridad de la instancia**.
2. Elige el tipo:
    - **Sin cifrar** (predeterminado): *Un .zip sin cifrar: quien tenga el archivo ve todos los datos y, en otra instancia, las claves de los proveedores de datos deben introducirse de nuevo.*
    - **Segura**: *Un .lfbk cifrado con una contraseña que elijas: solo esa contraseña lo abre, y una contraseña perdida no se puede recuperar. También incluye las claves de los proveedores de datos.* Consulta [Copias de seguridad seguras](secure.md#secure).
3. Para una copia de seguridad segura, escribe la contraseña en **Contraseña de la copia de seguridad** y de nuevo en **La misma contraseña otra vez**. Se aplican las reglas de una contraseña de cuenta, indicadas por el servidor: el medidor bajo el primer campo las enumera mientras escribes (*Al menos 12 caracteres*, *Una letra mayúscula*, *Una letra minúscula*, *Un número*, *Un carácter especial*) y muestra su seguridad. Mientras los dos campos no coincidan, aparece *Las dos contraseñas no coinciden.* y **Crear copia de seguridad** permanece desactivado.
4. Pulsa **Crear copia de seguridad**. Los campos de contraseña se vacían de inmediato; la tarjeta sigue la copia de seguridad fase por fase (una copia segura termina con *Cifrando con tu contraseña*).
5. Cuando aparezca **Copia de seguridad lista**, pulsa **Descargar**. El navegador guarda `librefolio-backup-20261015-121500.zip` (fecha y hora de inicio, en UTC), o `.lfbk` para una copia de seguridad segura, que la tarjeta marca como *Cifrado con tu contraseña: guárdalo en un lugar seguro, LibreFolio no puede recuperarlo.*

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="backup-ready" alt="Configuración, pestaña Copia de seguridad en Copia de seguridad lista: el nombre del archivo, su tamaño y fecha, con los botones Descargar y Eliminar del servidor" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Conviene saber:

- 🔑 **Guarda la contraseña de una copia de seguridad segura** en un gestor de contraseñas, aparte del archivo: LibreFolio no conserva ninguna copia y, sin ella, nadie abre el archivo, tú incluido.
- 💾 Una copia se queda en el servidor, en la lista de [Copias de seguridad conservadas en el servidor](kept.md#kept-backups), hasta que la elimines o la [limpieza automática](kept.md#backup-cleanup) la borre: descárgala también desde allí más tarde. Una copia en el mismo disco que los datos no es una copia de seguridad real: guárdala en otro lugar ([Mantener copias fuera del servidor](off_server.md#keep-copies)). **Eliminar del servidor** la borra de inmediato; **Crear una nueva copia de seguridad** inicia otra.
- ⚠️ **La copia de seguridad está completa, con advertencias**: la base de datos no superó su comprobación de integridad o tiene referencias rotas y se archivó tal como está; o algunos archivos quedaron fuera; o, en una copia de seguridad segura, la clave de instancia no se pudo usar y quedó fuera ([Crear una copia de seguridad segura](../backup_moving.md#secure-problems)). El archivo se escribe igualmente: lee las advertencias antes de confiar en él.
- 🚦 **Hay otra copia de seguridad en curso** (desde la aplicación o la línea de comandos): la tarjeta lo indica; vuelve a intentarlo cuando termine.

Qué hace la tarjeta con una copia de seguridad ya en curso:

| Copia de seguridad en curso | La tarjeta |
| --- | --- |
| Sin cifrar, iniciada desde esta u otra pestaña de la aplicación, cuya respuesta nunca llegó (se cayó la conexión al inicio) | No se pierde: la siguiente vez que pulses **Crear copia de seguridad**, la encuentra, la sigue y ofrece su descarga |
| Segura, no iniciada desde esta pestaña | Nunca se sigue: solo su contraseña abre el archivo. La tarjeta indica que hay otra copia de seguridad en curso |
| Cualquiera, mientras la tarjeta ya ofrece un archivo | Sigue ofreciendo el suyo y solo indica que hay otra copia de seguridad en curso |
| Iniciada desde la línea de comandos | No se sigue: su archivo va a otro lugar |

La tarjeta nunca dice qué copia de seguridad está en curso: la consola del navegador sí lo hace (id y origen).
