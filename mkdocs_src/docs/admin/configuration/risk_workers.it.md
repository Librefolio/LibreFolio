# 🧮 Worker del motore di rischio — regolazione avanzata {: #risk-workers }

Le simulazioni di rischio e le ottimizzazioni di portafoglio girano in processi worker separati, avviati al primo utilizzo. I predefiniti vanno bene per la maggior parte delle installazioni: aggiungi una variabile **nel `.env`** solo per cambiarli.

## `RISK_SIMULATION_WORKERS`, `RISK_OPTIMIZATION_WORKERS` {: #risk-simulation-workers }

Processi worker per tipo di job: più processi eseguono più job contemporaneamente.

**Predefinito**: `1` (1–8).

## `RISK_SIMULATION_QUEUE_CAPACITY`, `RISK_OPTIMIZATION_QUEUE_CAPACITY` {: #risk-simulation-queue-capacity }

Job che possono attendere un worker; oltre quel limite, le nuove richieste vengono rifiutate.

**Predefinito**: `2` (0–64).

## `RISK_SIMULATION_TIMEOUT_SECONDS`, `RISK_OPTIMIZATION_TIMEOUT_SECONDS` {: #risk-simulation-timeout-seconds }

Limite di tempo di un job, in secondi.

**Predefinito**: `120` / `60`.

## `RISK_SIMULATION_IDLE_TIMEOUT_SECONDS`, `RISK_OPTIMIZATION_IDLE_TIMEOUT_SECONDS` {: #risk-simulation-idle-timeout-seconds }

I worker inattivi si arrestano dopo questo numero di secondi e ripartono con il job successivo; `0` li mantiene in esecuzione.

**Predefinito**: `600`.
