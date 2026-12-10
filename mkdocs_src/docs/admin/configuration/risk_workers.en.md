# 🧮 Risk engine workers — advanced tuning {: #risk-workers }

Risk simulations and portfolio optimizations run in separate worker processes, started on first use. The defaults suit most installs: add a variable **to `.env`** only to change them.

## `RISK_SIMULATION_WORKERS`, `RISK_OPTIMIZATION_WORKERS` {: #risk-simulation-workers }

Worker processes per kind of job: more processes run more jobs at once.

**Default**: `1` (1–8).

## `RISK_SIMULATION_QUEUE_CAPACITY`, `RISK_OPTIMIZATION_QUEUE_CAPACITY` {: #risk-simulation-queue-capacity }

Jobs that can wait for a worker; beyond that limit, new requests are refused.

**Default**: `2` (0–64).

## `RISK_SIMULATION_TIMEOUT_SECONDS`, `RISK_OPTIMIZATION_TIMEOUT_SECONDS` {: #risk-simulation-timeout-seconds }

Time limit of one job, in seconds.

**Default**: `120` / `60`.

## `RISK_SIMULATION_IDLE_TIMEOUT_SECONDS`, `RISK_OPTIMIZATION_IDLE_TIMEOUT_SECONDS` {: #risk-simulation-idle-timeout-seconds }

Idle workers stop after this many seconds and start again with the next job; `0` keeps them running.

**Default**: `600`.
