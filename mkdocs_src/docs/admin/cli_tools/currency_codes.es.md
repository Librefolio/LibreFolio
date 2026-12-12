# 💱 Códigos de divisa que no son códigos ISO {: #currency-codes }

LibreFolio guarda una divisa solo como código alfabético ISO 4217 (`EUR`, `USD`). Una base de datos de una versión anterior también puede contener un nombre o un código numérico, guardado tal como se escribió: `Euro`, `978`.

Ese valor todavía se lee, pero una edición que vuelva a guardar su fila se rechaza hasta que se corrija el código, y sus importes no se suman con los del código ISO: `978` y `EUR` forman dos saldos. Una copia de seguridad restaurada puede volver a introducir esos valores.

Poco después de cada arranque, el registro avisa cuando la base de datos contiene alguno; LibreFolio no los cambia por sí mismo:

```text
Stored currency codes that are not ISO 4217 codes: an edit of their rows is refused until they are corrected (./dev.py db currencies lists them)
```

**En el host** o **en Docker con el servidor en ejecución** (`docker compose exec librefolio python dev.py db currencies`):

```bash
# Where each value is stored, how many rows hold it, and the ISO code it stands for
pipenv run ./dev.py db currencies

# Another database file, such as a copy
pipenv run ./dev.py db currencies /path/to/copy/app.db
```

El comando enumera los valores sin cambiar nada.

- 🔎 Cada línea indica el lugar (`transactions.currency`, `assets.currency`, los pasos de una ruta FX, la configuración de un proveedor, la divisa base de un usuario…), el valor, cuántas filas lo contienen y el código ISO que representa: `978` es `EUR`, `US DOLLAR` es `USD`.
- ➖ Un guion: ningún código único. Un nombre que comparten dos divisas (`Bolívar Soberano`: `VED` o `VES`), un valor que no es una divisa, o un código que cuenta céntimos en lugar de unidades (`GBX`, `ZAC`, `ILA`): ninguno debe renombrarse sin más.
- 🔤 Un código en minúsculas o con espacios (`eur`) también aparece en la lista: la divisa correcta, pero en una forma que las comparaciones exactas no detectan.
- 🧱 Un valor guardado como bytes sin procesar o como texto que no es UTF-8 válido, algo que solo contiene una base de datos dañada o hecha a mano, aparece en la notación de SQLite (`X'455552'`) con un guion: nunca es un código.
- 🚦 Salida `0` cuando todos los códigos son ISO, `1` cuando enumera alguno, `2` cuando no puede leer la base de datos.
