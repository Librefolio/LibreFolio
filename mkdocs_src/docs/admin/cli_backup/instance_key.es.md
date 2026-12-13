# 🗝️ La clave de instancia de otra instalación {: #backup-restore-instance-key }

**Dónde: terminal del servidor, carpeta de LibreFolio**, con el archivo de clave fuera del directorio de datos (Docker: un secreto que solo lee root, [Hacer copias de seguridad con Docker](docker.md#backup-docker)).

```bash
# A clear archive of another installation, with the instance key of that installation
pipenv run ./dev.py backup restore /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip --instance-key-file ~/old-instance.key
```

Resultado: la comprobación vuelve a cifrar en la copia los secretos de plugins guardados (como la clave de API de una fuente de datos) con la clave de esta instancia, que se queda como está.

Es necesario porque una copia de seguridad sin cifrar deja fuera la clave de instancia, y también lo hace un archivo seguro cuya clave vino del entorno: sus secretos guardados solo se abren con la clave de la instalación que lo hizo. Funciona con o sin `--dry-run`.

- 📁 El informe dice `Instance key: not included; given with --instance-key-file`, luego `Saved provider keys: <n> re-encrypted with this instance's key`.
- 📄 **El archivo**: una copia de `secrets/instance.key` de la instalación antigua, el archivo de su `LIBREFOLIO_INSTANCE_KEY_FILE` tal cual, o el valor de su `LIBREFOLIO_INSTANCE_KEY` escrito en un archivo tal como estaba en la variable, espacios incluidos.
- ✂️ Solo se descartan una marca de orden de bytes al principio y los saltos de línea al final, como para `--password-file`: una clave que funcionaba como variable funciona igual en el archivo.
- 🔑 Se lee primero, como el usuario que inició el comando, antes del cambio al propietario del directorio de datos, igual que `--password-file`: con `docker compose exec`, un secreto de Docker que solo lee root funciona. La misma regla que `--password-file`, «Un archivo en el que el comando pueda confiar» en [Un archivo seguro](secure.md#backup-secure): mantenlo fuera del directorio de datos.
- 🙈 La clave nunca se imprime. Solo la toma la línea de comandos: la interfaz web no lo hace, y una restauración desde Configuración › Administración › Copia de seguridad cuenta esos secretos como ilegibles.
- ℹ️ Una copia de seguridad con su propia clave se restaura con esa, sea cual sea el contenido del archivo: `ℹ️ The archive carries its own instance key: --instance-key-file is not used`.
- ⚠️ Una clave que no lee ningún secreto guardado no es la clave de la instalación que hizo la copia de seguridad: `⚠️ The key given with --instance-key-file reads none of the saved provider keys: it is not the key of the instance this backup came from`, antes de la línea que los cuenta.
- ⚠️ Si la clave de esta instancia no se puede usar, o no hay ninguna y la comprobación no puede crearla (`secrets/` no escribible), no se vuelve a cifrar nada, sea cual sea la clave dada: `⚠️ This instance's own key cannot be used, so nothing was re-encrypted with the key given: <problem>`.
    - `<problem>` es el `The instance key cannot be used: …` del registro de inicio (consulta [Comprobaciones de inicio](../configuration_security/startup_checks.md#startup-checks)) o, sin clave, `<path>: there is no instance key yet, and it could not be created`.
- ♻️ Los secretos que ya están bajo la clave de esta instancia, como en una copia de seguridad de esta misma instancia, se quedan como están.
- ❌ Sale con `1`, antes de comprobar nada, cuando el archivo no da la clave: `❌ instance key file: <path> does not exist (instance_key_unreadable)`. En lugar de `does not exist`, el mensaje puede decir:
    - `cannot be read (…)`, `is empty or blank`, `is not UTF-8 text`, `is not a regular file`;
    - `is larger than 65536 bytes, too large for a secret`;
    - `goes through a link inside the data directory: give the file itself, from outside it`.
- ❌ Una clave de menos de 32 caracteres lo detiene antes de que se haga la copia: `❌ The instance key given is too short: an instance key has at least 32 characters (instance_key_invalid)`.
