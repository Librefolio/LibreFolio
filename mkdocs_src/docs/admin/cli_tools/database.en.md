# 🗄️ Maintain the Database {: #maintain-the-database }

The commands that keep the database in shape. What an upgrade can stop at has a page of its own:

- [Two Accounts with the Same Email Address](email_case_conflict.md);
- [Post-Migration Fixes](post_migration_fixes.md);
- [Currency Codes That Are Not ISO Codes](currency_codes.md).

---

## ⬆️ Apply Migrations {: #apply-migrations }

Every start of the server applies the pending migrations by itself: you rarely need to do it by hand.

**On the host**, in the server's terminal, LibreFolio folder, **with the server stopped**: `db upgrade` refuses to run while the server answers on the configured port. `db current`, `db check` and `db currencies` change nothing and also run with the server up.

```bash
# Apply pending migrations
pipenv run ./dev.py db upgrade

# Show the migration the database is at
pipenv run ./dev.py db current

# Look for missing CHECK constraints: changes nothing, exits with 1 if any
pipenv run ./dev.py db check

# Check the file for damage, as a restore checks an archive (integrity, foreign keys,
# text that is not UTF-8, migration): read-only, exits with 1 if anything is found
pipenv run ./dev.py db check --integrity

# List the currency codes that are not ISO codes: changes nothing, exits with 1 if any
pipenv run ./dev.py db currencies

# Upgrade and check another database file, such as a copy
pipenv run ./dev.py db upgrade /path/to/copy/app.db
pipenv run ./dev.py db check /path/to/copy/app.db
```

`db upgrade` brings the database to the latest migration; `db current` prints the one it is at.

- 📄 Without a path, the commands use the configured database: the test one when [`LIBREFOLIO_TEST_MODE`](../configuration/tool_parameters.md#librefolio-test-mode) is on. A path names another SQLite file: a relative one starts at the project root, whatever folder you run the command from. The file must exist, except for `db upgrade`, which creates it (folder included) and brings it up to date.
- 🐳 **In Docker**, the path is inside the container: `LibreFolio-data/` is `/app/backend/data/prod-docker`, the database is `sqlite/app.db` in it.
    - `db current`, `db check` and `db currencies`: server running, `docker compose exec librefolio python dev.py db current <path>`.
    - `db upgrade` and `db downgrade`: server stopped (`docker compose stop librefolio`), then a one-off container, `docker compose run --rm librefolio python dev.py db upgrade <path>` ([details](../docker_advanced/commands.md#docker-exec)).
- 🔒 When a starting server or another command is already creating or migrating the same database, `db upgrade` waits, then goes on (Ctrl+C stops it); `db downgrade` refuses and changes nothing. A copy gets an empty `.migrate.lock` file beside it: you can delete it once no command is running on the copy.

---

## 🔧 Add Missing Global Settings {: #add-missing-global-settings }

**On the host** or **in Docker with the server running**:

```bash
pipenv run ./dev.py user init-settings
```

Adds the missing [Global Settings](../settings/index.md) with their default values, as every start does, but without starting the server; it never changes a value already set.

---

## 🧹 Reset the Database {: #reset-the-database }

**On the host**, in the server's terminal, LibreFolio folder, **with the server stopped**:

```bash
pipenv run ./dev.py db create-clean
```

With `LIBREFOLIO_TEST_MODE` on, the database deleted and created again is the test one.

!!! warning "All data will be lost"

    `db create-clean` deletes the database and creates an empty one. Like `db upgrade`, it refuses to run while the server is up. It also refuses, and deletes nothing, while a starting server or another command is creating or migrating the database. Uploaded files and broker reports stay on disk: [Database Initialization & Reset](../host_installation.md#database-reset).
