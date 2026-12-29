# 🤖 Para scripts: --json y --recover {: #backup-pending-json }

Un script, o una máquina que llega al servidor por `ssh`, lee el estado con `--json` y actúa con `--recover CHOICE`: no se pregunta nada en el terminal, y los códigos de salida son fijos. Solo `new_owner` pregunta, salvo que esté `--yes`.

**La línea JSON.** Con `--json`, `backup pending` escribe exactamente una línea en stdout: un objeto JSON, luego un salto de línea, sin color. Todo lo demás, incluidas las líneas de registro de LibreFolio, va a stderr. Sale con `0` siempre que se imprima la línea: un estado ilegible es un estado, no un error.

| Clave | Valor |
| --- | --- |
| `state` | `none`, `pending`, `in_progress`, `committed`, `rolled_back` o `unreadable` |
| `reason` | El motivo de reversión de un estado `rolled_back` (`first_start_failed`, `swap_interrupted`, `swap_failed`, `stage_missing`, `stage_expired`, `allowed_backups_not_enough`), `owner_assignment` para un estado `committed` cuya cuenta del propietario falló, o `io`, `not_a_file`, `invalid` para uno `unreadable`; `null` en caso contrario |
| `waiting` | Por qué un inicio no aplicó una restauración que espera: `backup_running`, `other_data_directory`, `server_running`, `instance_blocked`, `no_space` (no hay espacio para la copia de seguridad previa), o `null` |
| `backup_created_at` | Cuándo se hizo la copia de seguridad de la restauración, como `2026-10-23T03:00:12Z` (UTC); `null` sin estado, o con uno ilegible |
| `safety_copy` | `{"present": true, "at": "<date>Z"}` mientras se conserva la copia de seguridad previa de esta misma restauración, siendo `at` cuándo se hizo; si no, `{"present": false, "at": null}`. Con `unreadable`, `false` significa que no se sabe: lee `newest_safety_backup` |
| `choices` | Las palabras que acepta `--recover` ahora, en la tabla de abajo |
| `space` | Con `"waiting":"no_space"`, lo que la restauración necesita ahora, en la tabla de abajo; `null` en caso contrario, y cuando no se puede medir |
| `newest_safety_backup` | La copia de seguridad previa más reciente en `backups/`, de cualquier restauración y con cualquier `state`: `{"present": true, "at": "<date>Z"}`, o `{"present": false, "at": null}` cuando no hay ninguna. `"present": null` significa que no se sabe: algo en `backups/` no se pudo leer, y en el resto no hay ninguna |
| `previous_moves_data` | Si `--recover previous` mueve datos: siempre `false` |
| `owner_refusal` | En una instancia gestionada, por qué el propietario no tiene cuenta tras una restauración completada, en la tabla de abajo; `null` en los demás casos, y cuando no se sabe |
| `owner_changed` | Si un comando dio el lugar del propietario a una cuenta distinta de la elegida en la restauración, mientras la restauración esperaba a su propietario o con `new_owner`: `true` o `false`; `null` cuando no se sabe. No significa que el propietario tenga la cuenta: para eso, `reason` y `owner_refusal` son ambos `null` |

**`space`.** Un objeto con tres claves: `remedy`, en la tabla de abajo; `missing_bytes`, cuánto liberar para que el siguiente inicio aplique la restauración sin ningún otro permiso, `0` con `restart`; `backups`, cuántas copias de seguridad conservadas el permiso deja eliminar a la restauración, o le dejaría.

| `remedy` | Significa | Qué hacer |
| --- | --- | --- |
| `allow_removing_backups` | Eliminar copias de seguridad conservadas haría sitio, y nadie lo ha permitido | `backup pending --allow-removing-backups`, o libera espacio y reinicia |
| `free_space` | Ni siquiera eso bastaría | Libera `missing_bytes` y reinicia |
| `restart` | Ahora hay espacio, o lo que puede eliminarse basta | Reinicia LibreFolio |

Después de un `--recover`, la línea describe el estado **después** de él y añade `recover`, `{"choice": "<word>", "done": true}` o `false`, y, con un código de salida distinto de `0`, `error`, la palabra de la tabla de códigos de salida.

**`owner_refusal`.** Una sola palabra. Con `no_account` LibreFolio sirve; con cualquier otra no sirve datos hasta que el propietario tenga una cuenta.

| `owner_refusal` | Significa | Qué hacer |
| --- | --- | --- |
| `email_taken` | Otra cuenta tiene la dirección de `LIBREFOLIO_ADMIN_EMAIL`, o la tiene como nombre de usuario | [`user reassign-owner`](../users/command_line/reassign_owner.md#reassign-owner) con esa cuenta, o libera la dirección con [`user set-email`](../users/command_line/set_email.md#set-email) y luego `--recover owner` |
| `user_not_found` | La cuenta elegida en la restauración ya no existe | Lo que ofrece `choices`. `owner`: ocupa su lugar la cuenta que tiene la dirección del propietario. `new_owner`: nadie la tiene, así que crea [una cuenta para el propietario](pending.md#pending-new-owner), o usa [`user reassign-owner`](../users/command_line/reassign_owner.md#reassign-owner) con otra |
| `not_managed` | La instancia ya no tiene el perfil `managed` | Define de nuevo `LIBREFOLIO_PROFILE=managed` y luego `--recover owner` |
| `owner_email_not_set` | `LIBREFOLIO_ADMIN_EMAIL` no está definida | Defínela y luego `--recover owner` |
| `pending` | El próximo arranque asigna la cuenta | Reinicia LibreFolio |
| `no_account` | Ahora nadie está registrado como propietario | `new_owner` cuando `choices` lo ofrece, o [`user reassign-owner`](../users/command_line/reassign_owner.md#reassign-owner) |
| `unknown` | Un rechazo que esta versión no sabe nombrar | `backup pending` muestra su código |

**`owner_link`.** Un `--recover owner` o `new_owner` que da una cuenta al propietario añade también esta clave, con código de salida `0`:

- `sent`: el enlace para elegir la contraseña se envió por email;
- `not_sent`: no se pudo enviar ningún email. Repara el email y luego envía un enlace nuevo con [`user owner-link`](../users/command_line/owner_link.md#owner-link).

La clave no aparece cuando la cuenta se configura en el siguiente inicio, ni cuando la recuperación falla.

| `state` | Significa | `choices` |
| --- | --- | --- |
| `none` | Ninguna restauración confirmada, o la última descartada | ninguna |
| `pending` | Una restauración espera el siguiente inicio | `cancel` |
| `in_progress` | Un inicio la está aplicando, o la ha aplicado y aún no ha terminado | ninguna |
| `committed` | La última restauración está completada | ninguna, o `owner` cuando falló la asignación de la cuenta del propietario (`reason` es entonces `owner_assignment`). `new_owner`, siempre solo, cuando no se puede tomar a nadie para el propietario: tras un fallo así, o con `owner_refusal` `no_account` y `reason` `null` |
| `rolled_back` | La última restauración se deshizo, con su `reason` | ninguna |
| `unreadable` | El estado no se puede leer: [Un estado de restauración ilegible](pending.md#backup-pending-unreadable) | `previous` |

**Una segunda restauración, confirmada mientras el propietario de la primera no tiene cuenta.** Una instancia cerrada por su propietario sigue cerrada hasta que la segunda se complete, y `choices` contiene solo `cancel`: descártala para dar antes una cuenta al propietario.

Una vez descartada o deshecha, la línea vuelve a ser la de la primera restauración, nunca `rolled_back`, salvo que un disco lleno haya impedido escribirla: entonces sigue en `rolled_back` hasta el siguiente arranque. `backup pending` sin `--json` dice también por qué se deshizo.

Mientras tanto, una instancia cerrada por el propietario de la primera sigue cerrada hasta que este tenga su cuenta, diga lo que diga esta línea: `GET /api/v1/system/instance` responde con `restore_interrupted_reason` `owner_assignment`.

```json
{"state":"unreadable","reason":"invalid","waiting":null,"backup_created_at":null,"safety_copy":{"present":false,"at":null},"choices":["previous"],"space":null,"newest_safety_backup":{"present":true,"at":"2026-10-22T21:41:12Z"},"previous_moves_data":false,"owner_refusal":null,"owner_changed":null}
{"state":"pending","reason":null,"waiting":"server_running","backup_created_at":"2026-10-22T21:30:05Z","safety_copy":{"present":false,"at":null},"choices":["cancel"],"space":null,"newest_safety_backup":{"present":false,"at":null},"previous_moves_data":false,"owner_refusal":null,"owner_changed":false}
{"state":"pending","reason":null,"waiting":"no_space","backup_created_at":"2026-10-22T21:30:05Z","safety_copy":{"present":false,"at":null},"choices":["cancel"],"space":{"remedy":"allow_removing_backups","missing_bytes":220623667,"backups":4},"newest_safety_backup":{"present":false,"at":null},"previous_moves_data":false,"owner_refusal":null,"owner_changed":false}
{"state":"committed","reason":"owner_assignment","waiting":null,"backup_created_at":"2026-10-22T21:30:05Z","safety_copy":{"present":false,"at":null},"choices":["owner"],"space":null,"newest_safety_backup":{"present":false,"at":null},"previous_moves_data":false,"owner_refusal":"email_taken","owner_changed":false}
{"state":"committed","reason":"owner_assignment","waiting":null,"backup_created_at":"2026-10-22T21:30:05Z","safety_copy":{"present":false,"at":null},"choices":["new_owner"],"space":null,"newest_safety_backup":{"present":false,"at":null},"previous_moves_data":false,"owner_refusal":"user_not_found","owner_changed":false}
```

La línea nunca contiene un nombre de usuario, un correo, una ruta ni un identificador: quién confirmó, el directorio de datos y la copia comprobada no están en ella.

**Los códigos de salida.** Los mismos con o sin `--json`:

- `--recover previous` aparta el estado cuando no se puede leer, con LibreFolio detenido: no se mueve ningún dato;
- `--recover cancel` descarta la restauración en espera, con su copia comprobada;
- `--recover owner`, tras una restauración completada cuya cuenta del propietario falló, borra el error y lo intenta de nuevo de inmediato cuando ningún servidor sirve el directorio de datos (si no, en el siguiente inicio), y sale con `5` si vuelve a fallar (`owner_assignment_failed`). Si la cuenta elegida en la restauración ya no existe, toma la que tiene la dirección de `LIBREFOLIO_ADMIN_EMAIL`;
- `--recover new_owner --yes` crea enseguida [una cuenta para el propietario](pending.md#pending-new-owner), haya o no un servidor en marcha, y no dice el nombre de nadie. Una instancia cerrada vuelve a servir cuando la reinicias.

| Salida | Cuándo | `error` en la línea |
| --- | --- | --- |
| `0` | Hecho: el estado se apartó, la restauración en espera se descartó, o el propietario tiene una cuenta (o la recibe en el siguiente inicio) | ninguno |
| `2` | Error de uso: `--recover` sin elección, `--recover` con `--cancel`, o `--json` con `--cancel` (usa `--recover cancel`) o con `--allow-removing-backups`; `new_owner` sin `--yes`, con `--json` o sin terminal; `--yes` sin `new_owner` | ninguno: la línea no se escribe, no se lee nada |
| `3` | Nada que recuperar: no hay estado de restauración, o la elección ya se hizo | `nothing_to_recover` |
| `4` | La elección no es válida en este estado, como `previous` mientras el estado se puede leer, `cancel` mientras no se puede, o una palabra que no es una elección: nada cambia | `choice_not_valid` |
| `5` | Falló: LibreFolio está en marcha sobre este directorio de datos (`restore_in_use`), una versión anterior dejó datos en `.restore/previous/`, y no se tocó nada (`restore_apply_failed`: [qué hacer](../configuration_security/shutdown.md#exit-78)), la restauración no se puede descartar (`failed`), otro proceso está configurando la cuenta del propietario (`restore_in_use`), o la cuenta del propietario fue rechazada (`owner_assignment_failed`): no se declara nada hecho. Con un directorio de datos ausente, `5` también, pero sin línea: stdout vacío, stderr dice por qué | `restore_in_use`, `restore_apply_failed`, `owner_assignment_failed` o `failed` |

Ejecutada de nuevo, una elección no cambia nada: el segundo `--recover previous` no encuentra ningún estado ilegible, no cambia nada y sale con `3`; lo mismo para un segundo `--recover cancel`. Un script puede repetir `previous` o `cancel` hasta que lea `0` o `3`.

Cuando la restauración descartada se confirmó sobre otra cuyo propietario no tiene cuenta, un segundo `cancel` sale con `4`: la línea dice `committed`, y ya nada espera.

Un segundo `owner` o `new_owner` sale con `4`: dos ejecuciones nunca crean dos cuentas. Tras una interrumpida, vuelve a leer la línea y haz lo que diga `choices`. El propietario tiene su cuenta cuando `reason` y `owner_refusal` son ambos `null`.

Un script que lee el estado y recupera, en un servidor donde LibreFolio está detenido:

```bash
state=$(pipenv run ./dev.py backup pending --json 2>/dev/null)

if [ "$(echo "$state" | jq -r '.choices | index("previous") != null')" = "true" ]; then
    pipenv run ./dev.py backup pending --recover previous --json 2>/dev/null
    case $? in
        0|3) echo "the state was set aside" ;;
        5)   echo "failed: stop LibreFolio, read the log" >&2; exit 1 ;;
    esac
fi
```
