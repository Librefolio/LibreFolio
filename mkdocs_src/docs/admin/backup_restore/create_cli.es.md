# ⌨️ Hacer una copia de seguridad desde la línea de comandos {: #command-line }

`backup create` escribe el mismo archivo que la app, desde un terminal en el servidor: la vía para scripts y copias programadas. Todas las opciones, advertencias y errores: [Hacer una copia de seguridad de la instancia](../cli_backup/index.md#backup) y [Hacer copias de seguridad con Docker](../cli_backup/docker.md#backup-docker) en Herramientas de administración de la CLI: copias de seguridad.

---

## ⬇️ Hacerla {: #make-it }

**En el terminal del servidor**, desde la carpeta que contiene `docker-compose.yml` (Docker) o desde la carpeta de LibreFolio (instalación en el host):

```bash
# Docker: el archivo aparece en su propia carpeta de ./LibreFolio-data/backups/ en el host
docker compose exec librefolio python dev.py backup create

# Instalación en el host: el archivo va a su propia carpeta de backups/ en el directorio de datos
pipenv run ./dev.py backup create
```

El comando imprime la ruta del archivo y su `SHA-256:`.

- 🗃️ Sin `--output`, el archivo se queda en el servidor, en una carpeta propia dentro de `backups/` ([Copias de seguridad conservadas en el servidor](kept.md#kept-backups)).
- 📁 `--output` (`-o`) copia el archivo en otra carpeta que ya exista, o con un nombre propio; no se queda nada en `backups/`. Con Docker, la ruta está dentro del contenedor: usa una carpeta montada desde el host.
- 🔒 Solo el propietario del archivo puede leerlo (`0600`): con Docker, el usuario del contenedor.

---

## 🔐 Una copia de seguridad segura {: #secure-cli }

`--encrypt` crea una [copia de seguridad segura](secure.md#secure), `librefolio-backup-<date>-<time>.lfbk`, y pide la contraseña dos veces en el terminal:

```bash
docker compose exec librefolio python dev.py backup create --encrypt
```

Sin un terminal, da la contraseña de una de dos formas; cualquiera de las dos hace segura la copia por sí misma, con o sin `--encrypt`:

| Opción | De dónde viene la contraseña |
| --- | --- |
| `--password-file FILE` | Un archivo que contiene solo la contraseña, como un secreto de Docker; los saltos de línea al final no cuentan |
| `--password-stdin` | Una línea de la entrada estándar, desde una tubería; en un terminal, el comando la pide sin mostrarla |

- 🙈 No existe `--password`: todos los usuarios del servidor leen los comandos que se ejecutan (`ps`), y el shell los guarda en su historial.
- 📏 La contraseña sigue las reglas de Configuración › Administración › Copia de seguridad: al menos 12 caracteres, una letra mayúscula, una letra minúscula, un dígito y un símbolo. De lo contrario, el comando se detiene antes de escribir nada: `❌ The password of a backup needs at least 12 characters, with an uppercase and a lowercase letter, a digit and a symbol (password_too_weak: min_length, digit)`.
- 🤖 Sin un terminal (cron, script), `--encrypt` por sí solo se detiene: `❌ A password is needed: give it with --password-file or --password-stdin, or run the command at a terminal (password_required)`.

---

## 🐳 La contraseña como secreto de Docker {: #docker-secret }

1. **Junto a `docker-compose.yml`**, escribe la contraseña sola en un archivo, como `backup_password.txt`, nunca en `LibreFolio-data/` (quien tuviera los datos tendría también la contraseña). Luego `chmod 600 backup_password.txt` y guarda una copia de la contraseña en otro lugar: si se pierde, no se puede recuperar.
2. **En `docker-compose.yml`**, añade las líneas marcadas y deja el resto del servicio como está. Si el archivo ya tiene listas `secrets:`, como para `JWT_SECRET_FILE` («Secretos en archivos» en [Variables de entorno](../configuration/index.md)), añade las líneas a ellas.

    ```yaml
    services:
      librefolio:
        secrets:                              # añadido
          - backup_password                   # añadido
    secrets:                                  # añadido
      backup_password:                        # añadido
        file: ./backup_password.txt           # añadido
    ```

    Ejecuta `docker compose up -d`: el contenedor se recrea con el secreto.

3. **En el terminal del servidor**, crea la copia de seguridad con la ruta del secreto en el contenedor:

    ```bash
    docker compose exec librefolio python dev.py backup create --password-file /run/secrets/backup_password
    ```

---

<nav class="lf-step-nav" markdown>
[← Resumen](index.md){ .lf-step-nav__prev }
[2. Comprobar una copia de seguridad →](check.md){ .lf-step-nav__next }
</nav>
