# 🧮 Workers du moteur de risque — réglage avancé {: #risk-workers }

Les simulations de risque et les optimisations de portefeuille s'exécutent dans des processus workers séparés, démarrés à la première utilisation. Les valeurs par défaut conviennent à la plupart des installations : ajoutez une variable **à `.env`** uniquement pour les modifier.

## `RISK_SIMULATION_WORKERS`, `RISK_OPTIMIZATION_WORKERS` {: #risk-simulation-workers }

Processus workers par type de tâche : plus il y en a, plus de tâches peuvent s'exécuter simultanément.

**Valeur par défaut**: `1` (1–8).

## `RISK_SIMULATION_QUEUE_CAPACITY`, `RISK_OPTIMIZATION_QUEUE_CAPACITY` {: #risk-simulation-queue-capacity }

Tâches pouvant attendre un worker ; au-delà de cette limite, les nouvelles demandes sont refusées.

**Valeur par défaut**: `2` (0–64).

## `RISK_SIMULATION_TIMEOUT_SECONDS`, `RISK_OPTIMIZATION_TIMEOUT_SECONDS` {: #risk-simulation-timeout-seconds }

Limite de temps d'une tâche, en secondes.

**Valeur par défaut**: `120` / `60`.

## `RISK_SIMULATION_IDLE_TIMEOUT_SECONDS`, `RISK_OPTIMIZATION_IDLE_TIMEOUT_SECONDS` {: #risk-simulation-idle-timeout-seconds }

Les workers inactifs s'arrêtent après ce nombre de secondes et redémarrent à la tâche suivante ; `0` les maintient en fonctionnement.

**Valeur par défaut**: `600`.
