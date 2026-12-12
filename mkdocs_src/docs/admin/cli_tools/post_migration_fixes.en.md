# 🩹 Post-Migration Fixes {: #post-migration-fixes }

Right after the migrations, every start runs the **post-migration fixes**: repairs that a migration cannot make. Usually there is nothing to do. In the log (the server output, also saved in `logs/`) you may read:

| Log line | Meaning |
| --- | --- |
| ✅ `Post-migration fixes applied and verified` | A repair was made. On a large database that start is slower, once. |
| ⚠️ `Post-migration fix failed` | Database left as it was, server started normally. The warning gives the error and the copy of the database kept next to the original until you delete it (`app.db.pre-autoincrement-20261008T101500Z.bak`). The fix is tried again at the next start. |
| 🩺 `Post-migration fixes skipped` | The copy could not be made, or the database fails SQLite's integrity check. Nothing changed. |
| 🔗 `Foreign key violations already in the database, left as they are` | The database holds references to rows that no longer exist, listed in the warning. The fixes leave them as they are and still run: a fix fails only on a broken reference it would add itself. |

The empty file `app.db.post-migration.lock`, next to the database, makes the runs take turns when several workers start together: leave it in place.

The fixes:

- **`autoincrement`**: the id of a deleted user, broker, asset, transaction, FX conversion route or asset event is never given out again. While converting, it deletes the report folders of brokers that no longer exist, so that a new broker does not inherit them.
- **`orphan_pair_halves`**, once: repairs the transfers that a broker deletion left without their other half on the remaining brokers.
    - 📈 Securities received from the deleted broker → opening position at the transfer cost, from the transfer date. That broker's capital counts them at that cost, not at their market value on arrival, so its gain also includes what they gained before the transfer.

        Without a recorded cost they stay without one and the app reports an acquisition without a purchase value: enter the cost in the transaction.
    - 💶 Cash transfers with the deleted broker → deposits or withdrawals: capital and gain do not change.
    - 📤 Securities sent **to** the deleted broker: right after the fixes, at the same start, each transfer becomes an adjustment that takes the securities out of the sending broker, without a value: only the quantity goes down, and the cost counts as a realized loss on that broker.

        One log line each (`Lone transfer leg converted to an ADJUSTMENT-out without a value`). If the database fails SQLite's quick check, they stay as they were (`Lone transfer legs left as they are: the database failed its quick check`).

        If the whole step fails (`Lone transfer legs could not be converted; starting normally`), nothing is changed and the server starts anyway.
- **`event_types`**, once: repairs the asset events with a type LibreFolio does not know, such as `dividend` or `dividendo` written by hand in a CSV. Until now such an event made the whole list of the asset's events fail to load, so none was shown.
    - ✅ A type that differs only in letter case or spaces (`dividend`, ` Split `) is corrected.
    - 🗑️ An event whose type is still unknown is deleted. A linked transaction stays, without its event: link it again to the right event if you need to.

??? tip "⌨️ Run the fixes by hand — to preview them or retry a failed one"

    **On the host**, in the server's terminal, LibreFolio folder, **with the server stopped** (the script does not check it). In Docker: [Post-migration fixes with the server stopped](../docker_advanced/post_migration.md#post-migration-fixes).

    ```bash
    # Preview: report what would be fixed, change nothing
    pipenv run python -m backend.app.db.post_migration --dry-run

    # Apply the fixes
    pipenv run python -m backend.app.db.post_migration
    ```

    The script prints each fix as `clean` (nothing to do), `would_apply` (dry run), `applied` or `failed`, with the orphan broker folders, a kept copy and any error, then one line for each transfer of securities sent to a deleted broker (`Lone transfer leg …`); it exits with `1` when something failed.

    `--db PATH` and `--data-dir PATH` point it at another database or another data directory.

    To see what `orphan_pair_halves` will do on your database, run `--dry-run` before the first start of the new version: it prints `Fix orphan_pair_halves: would_apply` when there is something to repair.

    A warning lists the transactions by id, grouped by conversion (`TRANSFER->ADJUSTMENT`), with those that will stay without a cost and the transfers of securities sent to a deleted broker; these get one line each after the fixes (`would become an ADJUSTMENT-out without a value`).

    The script prints on the console what the server would write to the log: the warning and, on a real run, one line per transaction changed (with `LOG_LEVEL` at `INFO`, the default). It writes no log file: keep its output if you want a record of the repair.

🔗 How the fixes work inside: [Database Schema — Post-migration fixes](../../developer/architecture/database/post_migration.md#post-migration-fixes).
