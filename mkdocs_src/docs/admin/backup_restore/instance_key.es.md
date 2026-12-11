# 🗝️ Secretos guardados y la clave de la instancia {: #instance-key }

LibreFolio cifra con la **clave de la instancia** los secretos que guardas en la aplicación, como la clave de API de una fuente de datos. Solo esa clave puede leerlos: cuando una copia de seguridad llega a una instalación con otra clave, lo que importa es si la clave viajó con los datos.

---

## 🧳 Qué copias de seguridad llevan la clave {: #key-travels }

| Copia de seguridad | La clave de la instancia | Al restaurarla en una instalación con otra clave |
| --- | --- | --- |
| [Segura](secure.md#secure), clave generada por LibreFolio | Viaja con los datos | Los secretos se vuelven a cifrar con la clave de la instalación que la recibe: no hay nada que hacer |
| Clara; [sellada](../backup_sealed.md#sealed); segura con una clave del entorno (`LIBREFOLIO_INSTANCE_KEY`, `LIBREFOLIO_INSTANCE_KEY_FILE`) o no utilizable | Se queda fuera | Los secretos permanecen guardados pero ilegibles; LibreFolio nunca usa un valor incorrecto |

La instalación que recibe una copia de seguridad siempre conserva su propia clave: una restauración solo lee la que lleva el archivo. Un secreto ilegible aparece bajo su plugin en **Configuración › Plugins**: *Guardado, pero la clave de esta instancia no puede leerlo. Si un administrador puede volver a poner la clave anterior, eso va primero; si no, vuelve a introducirlo.*

!!! example "Una mudanza con una copia de seguridad clara"

    Tu servidor antiguo guardó las claves de API de dos proveedores de datos. Restauras una copia de seguridad clara en un servidor nuevo: el informe de restauración indica que *2 claves guardadas de proveedores de datos no se pueden leer con la clave de esta instancia*. Vuelve a poner la clave antigua como se indica a continuación y ambas volverán a funcionar; vuelve a introducirlas solo si la clave antigua se ha perdido.

---

## 🔑 Volver a poner la clave antigua {: #old-key-back }

Hazlo **antes** de que alguien vuelva a introducir un secreto: un secreto introducido con la clave nueva se vuelve ilegible en cuanto vuelve la antigua.

1. Detén LibreFolio.
2. **En el servidor, en `secrets/` del directorio de datos**: coloca tu copia de `secrets/instance.key` en lugar de la generada. O, **en `.env`**, vuelve a establecer el valor antiguo de la variable («La clave de la instancia» en [Variables de entorno](../configuration/index.md)).
3. Vuelve a iniciar LibreFolio.

---

## 🔁 Conservar la clave de esta instalación {: #keep-own-key }

Cuando la instalación conserva su propia clave, o ya tiene secretos cifrados con ella, pasa la clave antigua a la restauración en su lugar: **desde la línea de comandos**, restaura con `--instance-key-file` y tu copia de la clave antigua. La verificación vuelve a cifrar esos secretos con la clave de esta instalación ([La clave de la instancia de otra instalación](../cli_backup/instance_key.md#backup-restore-instance-key)).

??? info "🧾 Secretos de toda la instancia"

    Para un secreto guardado en la configuración de toda la instancia, cada inicio registra el error *Stored plugin secrets that the instance key cannot read: …*, con su recuento, hasta que se vuelvan a introducir o vuelva la clave antigua. Ningún plugin distribuido con LibreFolio guarda uno hoy en día.
