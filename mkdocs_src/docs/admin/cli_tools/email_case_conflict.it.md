# 🔤 Due account con lo stesso indirizzo email {: #email-case-conflict }

Un indirizzo email appartiene a un solo account, indipendentemente dalle maiuscole.

Se il database di una versione precedente ha due account con indirizzi che differiscono solo per le maiuscole (`Anna@example.com` e `anna@example.com`), l'aggiornamento si ferma alla migrazione che controlla questo e il server non si avvia.

Le migrazioni precedenti restano applicate, nessun account viene modificato, il prossimo avvio riparte da lì. Il log (o l'output di `db upgrade`) termina con un riepilogo fra due righe di separazione: il motivo, che cosa digitare e la pagina della guida sul database. Indica gli account per id e nome utente, mai per indirizzo; un `;` separa un gruppo dal successivo:

```text
==============================================================================
LibreFolio did not start: its database could not be upgraded.

Email addresses must be unique regardless of case (release 1.3), and these
accounts share one apart from upper and lower case: #3 'anna', #8 'anna_work'.
…
```

LibreFolio non unisce mai due account: assegna un altro indirizzo a tutti gli account di ogni gruppo tranne uno, poi avvia di nuovo LibreFolio.

=== "Sull'host"

    Nel terminale del server, cartella di LibreFolio:

    ```bash
    pipenv run ./dev.py user set-email <username> <new_email>
    ```

=== "Docker"

    Nella cartella di `docker-compose.yml`. Il server è il processo principale del contenitore, quindi il contenitore non resta attivo e `docker compose exec` non serve: usa un contenitore usa e getta.

    ```bash
    docker compose stop librefolio
    docker compose run --rm librefolio python dev.py user set-email <username> <new_email>
    docker compose start librefolio
    ```
