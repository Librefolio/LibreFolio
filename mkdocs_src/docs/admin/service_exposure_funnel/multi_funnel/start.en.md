# 🚀 3. Start and Approve the Funnel {: #3-startup-and-approval }

1. **On the server, in the folder of the `docker-compose.yml`**: start the stack, service and sidecar together.

    ```bash
    docker compose up -d
    ```

2. **In the Tailscale container log**: on the first start, the approval link for the new node appears.

    ```bash
    docker logs -f tailscale-librefolio
    ```

    ```text
    Funnel is enabled, but the list of allowed nodes in the tailnet policy file does not include the one you are using.
    To give access to this node you can edit the tailnet policy file, or visit:

             https://login.tailscale.com/f/funnel?node=nsKGo6k9ZF11CNTRL
    ```

3. **In the browser**: open the link, log in to Tailscale and approve the Funnel activation. Right after, the log confirms the public URL and the local proxy:

    ```text
    Available on the internet:

    https://librefolio.yourtailnet.ts.net/
    |-- proxy http://127.0.0.1:6040

    Press Ctrl+C to exit.
    ```

4. **From an outside network**: wait a few minutes for the MagicDNS records to propagate, then open the URL.

Result: the service is online. Nothing to configure in LibreFolio: Funnel sends `X-Forwarded-Proto: https` and socat passes it on, so the [session cookie](../../configuration/sessions.md#session-cookie-secure) is `Secure` with the default `SESSION_COOKIE_SECURE=auto` (see Level 3, Step 1).

To check the result: [Checking Connection Security](../../connection_checks.md#checklist).

??? question "🛠️ The container restarts in a loop or is marked unhealthy"

    A persistent problem is a container that keeps restarting (Docker, Portainer or CasaOS may also mark it *unhealthy*), not one that looks "running" but does not work.
    **In the log**, `docker logs tailscale-librefolio`: before each restart, the script prints what went wrong, usually followed by `Exiting so Docker restarts the container.` The most common causes:

    * **A flag in `TS_EXTRA_ARGS` has no value.** This optional variable (not in the compose file of [step 2](compose.md#step-2-configure-docker-compose)) passes extra flags to `tailscale up`, split on spaces. Write each value as `--flag=value` or `--flag value`: `--advertise-tags=tag:container` and `--advertise-tags tag:container` both work.

        A flag without a value makes `tailscale up` fail. The reason is on the line right after `Running 'tailscale up'`, above the help text that starts with `USAGE` (for example `flag needs an argument: -advertise-tags`), followed by `failed to auth tailscale: … tailscale up failed: exit status 2` and `containerboot exited before Tailscale was running.`
    * **A management panel truncated the value.** The environment-variable editor of CasaOS (and of similar panels) truncates a value at its second `=`: `TS_EXTRA_ARGS=--advertise-tags=tag:container` becomes `--advertise-tags`, which fails as above. In these panels, write the flags with a space: `--advertise-tags tag:container`.
    * **A required variable is missing**: the script stops at once with `HOST_IP is not set` (or the same message for `HOST_PORT` or `TAILSCALE_FUNNEL_PORT`).
    * **No internet at boot**: the container restarts until Tailscale starts, then works normally. This is expected.
    * **Very slow start**: the log shows `Tailscale is not running after 180s.`; raise `STARTUP_TIMEOUT`.
    * **Unhealthy, but not restarting**: no successful answer from `/healthz`. If you have just added it, check that `TS_ENABLE_HEALTH_CHECK=true` is set and that the URL of the `healthcheck` test matches `TS_LOCAL_ADDR_PORT`; otherwise, the node has no Tailscale IP at the moment.

    To trace every command of the script: **in the `docker-compose.yml`**, add `DEBUG=1` to the `environment` section, recreate the container and read the log again.

Because its auth key carries a tag, Tailscale disables key expiry for the container by default. With an untagged key, disable it as for the server (tip at the end of [Step 0](../../service_exposure.md)).

<nav class="lf-step-nav" markdown>
[← 2. Configure Docker Compose](compose.md){ .lf-step-nav__prev }
[Checking Connection Security →](../../connection_checks.md){ .lf-step-nav__next }
</nav>
