# ⏹️ Stopping the Server {: #shutdown }

When it is asked to stop, the server must do so within the **shutdown budget**: 8 seconds unless you change it,
counted from the signal (SIGTERM from `docker stop`, `docker compose down` or a restart; SIGINT from Ctrl+C).

**Where:** in the **`.env` file**.

## `LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS` {: #librefolio-shutdown-timeout-seconds }

The shutdown budget, in seconds. Raise it together with the container's own time (warning below).

**Default**: `8`.

A whole number from `2` to `600`, or `0` for no limit. A value that cannot be used does not stop the server, unlike
the [main options](../configuration/index.md#main-options): the log says
`Shutdown budget setting cannot be used: the default applies`, and the budget stays at 8 seconds.

## `UVICORN_TIMEOUT_GRACEFUL_SHUTDOWN` {: #uvicorn-timeout-graceful-shutdown }

How many seconds uvicorn, the web server, waits for the requests in flight.

**Default**: 3/8 of the budget: `3` with the default budget.

The Docker image and `./dev.py server` work it out from the budget. A value of your own wins: keep it below the
budget, which still counts for the whole stop.

## ⏱️ How the Budget Is Spent {: #budget }

In this order:

1. **Requests in flight**: the web server accepts no new ones and gives those already running 3/8 of the budget, 3
   seconds by default. Then it cancels those still running, such as a long broker import: what they had not saved
   yet goes back to the previous state (rollback), and they are repeated once LibreFolio is back.
   A Tool plan being calculated does not wait: it ends at once, at the signal. The page keeps the plan it already
   shows, or says that the service is unavailable and offers to retry.
2. **The server's own work**: scheduled syncs, worker processes, caches… stop one after the other, each within the
   time left. The last step ends the child processes still running (broker imports, risk simulations, Tools): none
   outlives the server.
3. **Budget exhausted**: if anything still holds the server, it ends anyway with exit status 1, and the log says what
   was still running: `Shutdown budget exhausted: ending the process`.

!!! warning "🐳 Give the container more time than the budget"

    Docker gives a container 10 seconds to stop, then kills it: the default budget of 8 seconds fits.
    If you raise `LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS`, give the container at least 2 seconds more, otherwise Docker kills
    the server after 10 seconds, whatever its budget.

    **In `docker-compose.yml`**, on the `librefolio` service, leave the rest as it is and add:

    ```yaml
    services:
      librefolio:
        stop_grace_period: 32s  # for LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS=30
    ```

    Then run `docker compose up -d`.

`./dev.py server` keeps that margin by itself: after a Ctrl+C it waits up to the budget plus 2 seconds, then ends the
server ([Start the Server](../cli_tools/server.md#start-the-server)).
