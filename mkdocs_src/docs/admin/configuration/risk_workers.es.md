# 🧮 Workers del motor de riesgo — configuración avanzada {: #risk-workers }

Las simulaciones de riesgo y las optimizaciones de cartera se ejecutan en procesos worker separados, que se inician en el primer uso. Los valores predeterminados son adecuados para la mayoría de las instalaciones: añade una variable **a `.env`** solo para cambiarlos.

## `RISK_SIMULATION_WORKERS`, `RISK_OPTIMIZATION_WORKERS` {: #risk-simulation-workers }

Procesos worker por tipo de tarea: cuantos más procesos, más tareas se ejecutan a la vez.

**Valor predeterminado**: `1` (1–8).

## `RISK_SIMULATION_QUEUE_CAPACITY`, `RISK_OPTIMIZATION_QUEUE_CAPACITY` {: #risk-simulation-queue-capacity }

Tareas que pueden esperar a un worker; más allá de ese límite, las nuevas solicitudes se rechazan.

**Valor predeterminado**: `2` (0–64).

## `RISK_SIMULATION_TIMEOUT_SECONDS`, `RISK_OPTIMIZATION_TIMEOUT_SECONDS` {: #risk-simulation-timeout-seconds }

Límite de tiempo de una tarea, en segundos.

**Valor predeterminado**: `120` / `60`.

## `RISK_SIMULATION_IDLE_TIMEOUT_SECONDS`, `RISK_OPTIMIZATION_IDLE_TIMEOUT_SECONDS` {: #risk-simulation-idle-timeout-seconds }

Los workers inactivos se detienen tras este número de segundos y se reinician con la siguiente tarea; `0` los mantiene en ejecución.

**Valor predeterminado**: `600`.
