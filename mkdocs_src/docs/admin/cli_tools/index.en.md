# 🛠️ Command-Line Tools

`dev.py` runs the administration tasks: starting the server, managing users and invitations, maintaining the database, backing up the instance. Each page says **where** to run the command and when it needs the server stopped.

!!! tip "Where to run the commands"

    | Installation | Where | Command form |
    | --- | --- | --- |
    | **On the host** | Terminal on the server, in the LibreFolio folder (the project root), Pipenv environment | `pipenv run ./dev.py <command>` — or `./dev.py <command>` after `pipenv shell` |
    | **Docker, server running** | Terminal on the host, in the folder of `docker-compose.yml` | `docker compose exec librefolio python dev.py <command>` |
    | **Docker, server stopped** | Same terminal | `docker compose stop librefolio`, then `docker compose run --rm librefolio python dev.py <command>` (one-off container), then `docker compose start librefolio` |

    - There is no `pipenv run` in the container: the image installs the dependencies globally.
    - `docker compose exec` starts the command as root, and `dev.py` then switches to the server's user by itself, so the files it creates stay writable by the server; `LIBREFOLIO_ALLOW_ROOT=1` keeps root ([details](../docker_advanced/commands.md#docker-exec)).
    - The commands `user`, `db current`, `db check`, `db currencies`, `backup create`, `backup inspect`, `backup restore`, `backup decrypt` and `backup pending` work in the image ([Back Up with Docker](../cli_backup/docker.md#backup-docker)). `db upgrade` and `db downgrade` need the server stopped, so the third form ([Apply Migrations](database.md#apply-migrations)). Development commands such as `test` are not part of the image.

!!! info "📚 This guide is in several pages"

    | Page | Commands |
    | --- | --- |
    | [Start the Server](server.md) | `server` and its options |
    | [Maintain the Database](database.md) | `db upgrade`, `db current`, `db check`, `db currencies`, `user init-settings`, `db create-clean` |
    | [Users from the Command Line](../users/command_line/index.md) | `user …`: accounts, invitations, reset links |
    | [CLI Admin Tools: Backups](../cli_backup/index.md) | `backup …` |

    What an upgrade can stop at: [Two Accounts with the Same Email Address](email_case_conflict.md),
    [Post-Migration Fixes](post_migration_fixes.md), [Currency Codes That Are Not ISO Codes](currency_codes.md).

---

## 📋 Full Command Tree {: #full-command-tree }

```bash
# Every command, by category
pipenv run ./dev.py --help

# The options of one command
pipenv run ./dev.py server --help
```

??? info "👩‍💻 Developer and documentation commands"

    - **Frontend**: `pipenv run ./dev.py front build`, `front dev`, `front check` — [Frontend Development](../../developer/frontend/index.md)
    - **Testing**: `pipenv run ./dev.py test all` — [Test Walkthrough](../../developer/test-walkthrough/index.md)
    - **API Client**: `pipenv run ./dev.py api sync` — [API Overview](../../developer/api/overview.md)
    - **i18n**: `pipenv run ./dev.py i18n audit` — [Internationalization](../../developer/frontend/i18n/index.md)
    - **Documentation**: `pipenv run ./dev.py mkdocs deploy` publishes this documentation to GitHub Pages; `pipenv run ./dev.py mkdocs gallery` regenerates the screenshots with Playwright on a test server (`--no-populate` keeps the current test data).

    The full developer toolkit: [Developer Workflow Guide](../../developer/dev_workflow.md).

---

## 🔗 Related {: #related }

- 📄 **[CLI Admin Tools: Backups](../cli_backup/index.md)** — Back Up the Instance
