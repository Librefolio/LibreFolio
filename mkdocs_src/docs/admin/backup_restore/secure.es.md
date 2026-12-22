# 🔐 Copias de seguridad seguras {: #secure }

Una copia de seguridad segura es la versión archivada de una copia de seguridad en claro, cifrada con una contraseña que elijas y guardada en un fichero propio de LibreFolio: `.lfbk`. Se crea desde [Configuración › Administración › Copia de seguridad](create_app.md#settings-backup) o con `backup create --encrypt` en la [línea de comandos](create_cli.md#secure-cli); tanto la comprobación como la restauración la admiten, siempre que se proporcione su contraseña.

!!! warning "🆘 Una contraseña perdida no se puede recuperar"

    LibreFolio no guarda ninguna copia de ella, y nada más abre el archivo. Guárdala en un gestor de contraseñas, separada del archivo.

---

## 🛡️ Qué protege {: #protects }

- 💼 **El archivo en reposo.** Un disco perdido, un portátil robado, una copia en la nube o en un NAS: sin la contraseña no se puede leer nada, ni los datos ni los nombres de los archivos. Un archivo modificado o truncado se detecta al abrirlo y se rechaza.
- 🗝️ **Las claves de los proveedores de datos viajan con ella**, cuando es LibreFolio quien generó la clave de la instancia: la restauración las vuelve a cifrar con la clave de la instalación que la recibe ([La clave de la instancia](instance_key.md#instance-key)). Una clave que establezcas tú mismo (`LIBREFOLIO_INSTANCE_KEY`, `LIBREFOLIO_INSTANCE_KEY_FILE`) nunca sale de la instalación.
- ⏳ **Lento de adivinar.** La clave del archivo se deriva de la contraseña mediante scrypt: 32 MiB de memoria y aproximadamente una décima de segundo por intento; insignificante para una copia de seguridad, lento para quien prueba contraseñas una tras otra. De ahí las reglas: al menos 12 caracteres, una letra mayúscula, una letra minúscula, un dígito y un símbolo.

---

## 👁️ Qué no protege {: #does-not-protect }

Quien conozca la contraseña lee todo: los datos de todos los usuarios y las claves de los proveedores de datos. Dásela solo a quien pueda restaurar la copia de seguridad, nunca junto con el archivo.

Para copias de seguridad creadas sin nadie ante el teclado, sin contraseña en el disco del servidor, usa una [copia de seguridad sellada](../backup_sealed.md#sealed): solo la abre una clave privada tuya.

??? info "💽 El archivo en claro en el servidor, mientras se crea la copia de seguridad"

    El archivo en claro se escribe primero, en la [carpeta de trabajo](../filesystem.md#work-folder) de la copia de seguridad, fuera del directorio de datos, que solo el usuario del servidor puede abrir. Se elimina en cuanto se escribe el `.lfbk`, y también cuando falla la copia de seguridad.

    Tras una interrupción brusca (corte de corriente, `kill -9`), el siguiente arranque de LibreFolio elimina lo que quedó en claro, y la copia de seguridad debe hacerse de nuevo. Una comprobación descifra la copia de seguridad de la misma manera: [Comprobar una copia de seguridad](check.md#check).

El diseño, para desarrolladores: [Copias de seguridad seguras (`.lfbk`)](../../developer/architecture/security/secure-backups.md#secure-backups).

---

<nav class="lf-step-nav" markdown>
[← Resumen](index.md){ .lf-step-nav__prev }
[2. Comprobar una copia de seguridad →](check.md){ .lf-step-nav__next }
</nav>
