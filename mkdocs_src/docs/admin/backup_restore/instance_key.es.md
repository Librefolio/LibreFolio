# 🗝️ Secretos guardados y clave de la instancia {: #instance-key }

🗝️ **Secretos guardados y la clave de instancia.** Lo que LibreFolio cifró con la clave de instancia, como la clave de API de una fuente de datos guardada en la aplicación, solo se puede leer con esa clave:

| Copia de seguridad | La clave de instancia | Restaurada en una instalación con otra clave |
| --- | --- | --- |
| [Segura](secure.md#secure), clave generada por LibreFolio | Viaja con los datos | Los secretos se vuelven a cifrar con la clave de la instalación que la recibe: no hay nada que hacer |
| Sin cifrar; [sellada](../backup_sealed.md#sealed); segura con una clave del entorno (`LIBREFOLIO_INSTANCE_KEY`, `LIBREFOLIO_INSTANCE_KEY_FILE`) o no utilizable | Se queda fuera | Los secretos siguen guardados pero son ilegibles; LibreFolio nunca usa un valor incorrecto. **Configuración › Plugins** indica debajo de cada uno *Guardado, pero la clave de esta instancia no puede leerlo. Si un administrador puede volver a poner la clave anterior, eso va primero; si no, vuelve a introducirlo.* |

Si aún tienes la clave antigua, vuelve a ponerla **antes** de que nadie introduzca un secreto de nuevo: un secreto introducido con la clave nueva se volvería ilegible en cuanto volviera la antigua. Vuelve a introducir los secretos solo si la clave antigua se ha perdido.

1. Detén LibreFolio.
2. **En el servidor, en `secrets/` del directorio de datos**: coloca tu copia de `secrets/instance.key` en lugar de la generada. O bien, **en `.env`**, vuelve a establecer el valor antiguo de la variable («La clave de instancia» en [Variables de entorno](../configuration/index.md)).
3. Vuelve a iniciar LibreFolio.

Si la instalación conserva su propia clave, o sus secretos ya están cifrados con su clave, toma la clave antigua en la restauración: **desde la línea de comandos**, restaura con `--instance-key-file` y tu copia de la clave antigua; la comprobación vuelve a cifrar esos secretos con la clave de esta instalación ([La clave de instancia de otra instalación](../cli_backup/instance_key.md#backup-restore-instance-key)).

Para los ajustes de toda la instancia, cada inicio registra el error *Stored plugin secrets that the instance key cannot read: …*, con su recuento, hasta que se vuelvan a introducir o vuelva la clave antigua. Ningún plugin incluido con LibreFolio guarda uno hoy.
