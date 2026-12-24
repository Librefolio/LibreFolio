# 🔤 Two Accounts with the Same Email Address {: #email-case-conflict }

An email address belongs to one account only, whatever its capitals.

If the database of an earlier version has two accounts with addresses that differ only in capitals (`Anna@example.com` and `anna@example.com`), the upgrade stops at the migration that checks this and the server does not start.

The earlier migrations stay applied, no account is changed, the next start picks up from there. The log (or the output of `db upgrade`) ends with a summary between two rules: why, what to type and the guide's page on the database. It names the accounts by id and username, never by address; a `;` separates one group from the next:

```text
==============================================================================
LibreFolio did not start: its database could not be upgraded.

Email addresses must be unique regardless of case (release 1.3), and these
accounts share one apart from upper and lower case: #3 'anna', #8 'anna_work'.
…
```

LibreFolio never merges two accounts: give all but one account of each group another address, then start LibreFolio again.

=== "On the host"

    In the server's terminal, LibreFolio folder:

    ```bash
    pipenv run ./dev.py user set-email <username> <new_email>
    ```

=== "Docker"

    In the folder of `docker-compose.yml`. The server is the container's main process, so the container does not stay up and `docker compose exec` is no use: use a one-off container.

    ```bash
    docker compose stop librefolio
    docker compose run --rm librefolio python dev.py user set-email <username> <new_email>
    docker compose start librefolio
    ```
