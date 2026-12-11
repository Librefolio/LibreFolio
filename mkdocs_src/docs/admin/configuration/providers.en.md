# 📈 Price providers and broker imports {: #providers-and-imports }

**Provider pauses**, the first two options: during a pause no request reaches the provider. On by default. A provider's `Retry-After` may still ask for more, up to one day. A value that cannot be used in either variable does not stop the server: the log has an error and both defaults apply.

## `LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS` {: #librefolio-provider-cooldown-base-seconds }

The first pause of a price provider that answers «too many requests» (HTTP 429); each refusal in a row doubles the next pause. A whole number of seconds from `0` to `86400`; `0` turns the pauses off. See [Provider Pauses](../settings/provider_pauses.md#provider-pauses).

**Default**: `60`.

## `LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS` {: #librefolio-provider-cooldown-max-seconds }

The longest pause the doubling reaches: a whole number of seconds from `1` to `86400`, not below the first pause while the pauses are on. A provider's `Retry-After` may still ask for more, up to one day. See [How Long a Pause Lasts](../settings/provider_pauses.md#provider-pauses-length).

**Default**: `3600`.

## `LIBREFOLIO_PROBE_RATE_LIMIT` {: #librefolio-probe-rate-limit }

How many times a minute one user may test the settings of a price provider (**Test Configuration** in the asset form; **Ask Provider** counts too). A whole number from `0` to `10000`; `0` turns the limit off.

**Default**: `30`.

The tests may call the provider; past the limit, the form tells the user when to try again.

`0` only for a test instance (`./dev.py server --test` does it): the log has a warning at every start. Read at every test: a change applies without a restart. A value that cannot be used does not stop the server: the log has an error and `30` applies.

## `LIBREFOLIO_BRIM_PREWARM` {: #librefolio-brim-prewarm }

Optional. `true` makes the workers for importing broker reports ready at startup, with the import plugins loaded. See [BRIM Architecture → Preload and warm-up](../../developer/backend/brim/architecture/concurrency.md#parse-pool-warm-up).

**Default**: `false` (`true` in test mode).

The first broker import after a start is about 4 seconds faster, for about 80 MB of memory from startup and about 1.4 seconds of CPU at every start; on a small cloud machine they cost more than the seconds they save, so it is off.

Valid values: `true` or `false`; `1`/`0`, `yes`/`no` and `on`/`off` too, in any case. Any other value does not stop the server, unlike the main options: the log has a warning at startup and the option stays off.
