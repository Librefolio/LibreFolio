# 🤖 For Scripts: --json and --recover {: #backup-pending-json }

A script, or a machine that reaches the server over `ssh`, reads the state with `--json` and acts with `--recover CHOICE`: nothing is asked on the terminal, and the exit codes are fixed.

**The JSON line.** With `--json`, `backup pending` writes exactly one line on stdout: a JSON object, then a newline, no colour. Everything else, LibreFolio's log lines included, goes to stderr. It exits with `0` whenever the line is printed: an unreadable state is a state, not an error.

| Key | Value |
| --- | --- |
| `state` | `none`, `pending`, `in_progress`, `committed`, `rolled_back` or `unreadable` |
| `reason` | The rollback reason of a `rolled_back` state (`first_start_failed`, `swap_interrupted`, `swap_failed`, `stage_missing`, `stage_expired`, `allowed_backups_not_enough`), `owner_assignment` for a `committed` state whose owner's account failed, or `io`, `not_a_file`, `invalid` for an `unreadable` one; `null` otherwise |
| `waiting` | Why a start did not apply a restore that waits: `backup_running`, `other_data_directory`, `server_running`, `instance_blocked`, `no_space` (no room for the safety backup), or `null` |
| `backup_created_at` | When the backup of the restore was made, as `2026-10-23T03:00:12Z` (UTC); `null` with no state, or an unreadable one |
| `safety_copy` | `{"present": true, "at": "<date>Z"}` while the safety backup of this very restore is kept, `at` being when it was made; otherwise `{"present": false, "at": null}`. With `unreadable`, `false` means that it is not known: read `newest_safety_backup` |
| `choices` | The words `--recover` accepts now, in the table below |
| `space` | With `"waiting":"no_space"`, what the restore needs now, in the table below; `null` otherwise, and when it cannot be measured |
| `newest_safety_backup` | The newest safety backup in `backups/`, of any restore and in any `state`: `{"present": true, "at": "<date>Z"}`, or `{"present": false, "at": null}` when there is none. `"present": null` means that it is not known: something in `backups/` could not be read, and what could holds none |
| `previous_moves_data` | Whether `--recover previous` moves data: always `false` |
| `owner_refusal` | On a managed instance, why the owner has no account after a completed restore, in the table below; `null` otherwise, and when it is not known |
| `owner_changed` | Whether, while the restore waited for its owner, a command gave the owner's place to an account other than the one chosen at the restore: `true` or `false`; `null` when it is not known. It does not mean that the owner has the account: that is `reason` and `owner_refusal` both `null` |

**`space`.** An object with three keys: `remedy`, in the table below; `missing_bytes`, how much to free for the next start to apply the restore with no other permission, `0` with `restart`; `backups`, how many kept backups the permission lets the restore delete, or would let it.

| `remedy` | It means | What to do |
| --- | --- | --- |
| `allow_removing_backups` | Deleting kept backups would make room, and nobody allowed it | `backup pending --allow-removing-backups`, or free some space and restart |
| `free_space` | Not even that would be enough | Free `missing_bytes`, then restart |
| `restart` | There is room now, or what may go is enough | Restart LibreFolio |

After a `--recover`, the line describes the state **after** it and adds `recover`, `{"choice": "<word>", "done": true}` or `false`, and, with an exit code other than `0`, `error`, the word of the exit-code table.

**`owner_refusal`.** One word. With `no_account` LibreFolio serves; with any other it serves no data until the owner has an account.

| `owner_refusal` | It means | What to do |
| --- | --- | --- |
| `email_taken` | Another account has the address of `LIBREFOLIO_ADMIN_EMAIL`, or has it as its username | [`user reassign-owner`](../users/command_line/reassign_owner.md#reassign-owner) with that account, or free the address with [`user set-email`](../users/command_line/set_email.md#set-email), then `--recover owner` |
| `user_not_found` | The account chosen at the restore is no longer there | `--recover owner`: the account that has the owner's address takes its place. When nobody has it, [`user reassign-owner`](../users/command_line/reassign_owner.md#reassign-owner) with another account |
| `not_managed` | The instance no longer has the `managed` profile | Set `LIBREFOLIO_PROFILE=managed` again, then `--recover owner` |
| `owner_email_not_set` | `LIBREFOLIO_ADMIN_EMAIL` is not set | Set it, then `--recover owner` |
| `pending` | The next start gives the account | Restart LibreFolio |
| `no_account` | Nobody is recorded as the owner now | [`user reassign-owner`](../users/command_line/reassign_owner.md#reassign-owner) |
| `unknown` | A refusal this version cannot name | `backup pending` shows its code |

**`owner_link`.** A `--recover owner` that sets the owner's account also adds this key, with exit code `0`:

- `sent`: the link to choose the password was emailed;
- `not_sent`: no email could be sent. Repair the email, then send a new link with [`user owner-link`](../users/command_line/owner_link.md#owner-link).

The key is absent when the account is set at the next start, and when the recovery fails.

| `state` | It means | `choices` |
| --- | --- | --- |
| `none` | No restore confirmed, or the last one dropped | none |
| `pending` | A restore waits for the next start | `cancel` |
| `in_progress` | A start is applying it, or has applied it and has not completed yet | none |
| `committed` | The last restore is completed | none, or `owner` when the assignment of the owner's account failed (`reason` is then `owner_assignment`) |
| `rolled_back` | The last restore was undone, with its `reason` | none |
| `unreadable` | The state cannot be read: [An Unreadable Restore State](pending.md#backup-pending-unreadable) | `previous` |

```json
{"state":"unreadable","reason":"invalid","waiting":null,"backup_created_at":null,"safety_copy":{"present":false,"at":null},"choices":["previous"],"space":null,"newest_safety_backup":{"present":true,"at":"2026-10-22T21:41:12Z"},"previous_moves_data":false,"owner_refusal":null,"owner_changed":null}
{"state":"pending","reason":null,"waiting":"server_running","backup_created_at":"2026-10-22T21:30:05Z","safety_copy":{"present":false,"at":null},"choices":["cancel"],"space":null,"newest_safety_backup":{"present":false,"at":null},"previous_moves_data":false,"owner_refusal":null,"owner_changed":false}
{"state":"pending","reason":null,"waiting":"no_space","backup_created_at":"2026-10-22T21:30:05Z","safety_copy":{"present":false,"at":null},"choices":["cancel"],"space":{"remedy":"allow_removing_backups","missing_bytes":220623667,"backups":4},"newest_safety_backup":{"present":false,"at":null},"previous_moves_data":false,"owner_refusal":null,"owner_changed":false}
{"state":"committed","reason":"owner_assignment","waiting":null,"backup_created_at":"2026-10-22T21:30:05Z","safety_copy":{"present":false,"at":null},"choices":["owner"],"space":null,"newest_safety_backup":{"present":false,"at":null},"previous_moves_data":false,"owner_refusal":"email_taken","owner_changed":false}
```

The line never holds a username, an email, a path or an identifier: who confirmed, the data directory and the checked copy are not in it.

**The exit codes.** The same with or without `--json`:

- `--recover previous` sets the state aside when it cannot be read, with LibreFolio stopped: no data moves;
- `--recover cancel` drops the restore waiting, with its checked copy;
- `--recover owner`, after a completed restore whose owner's account failed, clears the error and tries again at once when no server serves the data directory (otherwise at the next start), and exits with `5` if it fails again (`owner_assignment_failed`). If the account chosen at the restore is no longer there, it takes the one that has the address of `LIBREFOLIO_ADMIN_EMAIL`.

| Exit | When | `error` in the line |
| --- | --- | --- |
| `0` | Done: the state was set aside, or the restore waiting was dropped | none |
| `2` | A usage error: `--recover` without a choice, `--recover` with `--cancel`, or `--json` with `--cancel` (use `--recover cancel`) or with `--allow-removing-backups` | none: the line is not written |
| `3` | Nothing to recover: no restore state, or the choice was already done | `nothing_to_recover` |
| `4` | The choice is not valid in this state, such as `previous` while the state can be read, `cancel` while it cannot, or a word that is not a choice: nothing changes | `choice_not_valid` |
| `5` | It failed: LibreFolio is running on this data directory (`restore_in_use`), an earlier version left data in `.restore/previous/`, and nothing was touched (`restore_apply_failed`: [what to do](../configuration_security/shutdown.md#exit-78)), the restore cannot be dropped (`failed`): nothing is claimed done. With a missing data directory, `5` too, but no line: stdout empty, stderr says why | `restore_in_use`, `restore_apply_failed` or `failed` |

Run again, a choice changes nothing: the second `--recover previous` finds no unreadable state, changes nothing and exits with `3`; the same for a second `--recover cancel`. A script may repeat `previous` or `cancel` until it reads `0` or `3`.

A script that reads the state and recovers, on a server where LibreFolio is stopped:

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
