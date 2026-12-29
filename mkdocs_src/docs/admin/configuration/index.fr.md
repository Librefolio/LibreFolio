# 📝 Configuration

Les options de démarrage de LibreFolio se trouvent dans un fichier `.env` : ports, dossier de données, journalisation, sessions de connexion, inscriptions, secrets et quelques fonctionnalités facultatives.

**Où le placer** : dans le fichier `.env` du dossier de LibreFolio (la racine du projet ; avec Docker, le dossier de `docker-compose.yml`). Avec Docker, les mêmes variables fonctionnent aussi dans le bloc `environment:` de `docker-compose.yml`, qui l'emporte sur `.env`. LibreFolio lit `.env` à son démarrage.

Les options que vous modifiez depuis l'application sont quant à elles les [Paramètres globaux](../settings/index.md).

!!! info "📚 Ce guide est réparti sur plusieurs pages"

    - [Configuration : secrets et paramètres des plugins](../configuration_secrets/index.md) : les options qui sont des secrets, comment les lire depuis des fichiers, la clé d'instance et les paramètres des plugins.
    - [Configuration : contrôles et protections](../configuration_security/index.md) : ce que LibreFolio vérifie à son démarrage, les protections du navigateur (Content-Security-Policy, protection contre l'encadrement) et comment il s'arrête.
    - [Configuration : comptes et recherche d'actifs](../configuration_accounts/index.md) : qui peut s'inscrire, la limite des connexions échouées, l'administrateur initial, l'ordre des fournisseurs de prix dans la recherche et la recherche web.

---

## 🔧 Créer le fichier `.env` {: #create-the-env-file }

**Dans le dossier de LibreFolio**, depuis un terminal :

1. Copiez le fichier d'exemple :

    ```bash
    cp .env.example .env
    ```

    Vous obtenez un `.env` avec toutes les options, regroupées par fonction. Avec l'image Docker préconstruite, le guide [Installation Docker](../../user/installation.md) télécharge le même exemple sous le nom `.env`.

2. Modifiez les valeurs dont vous avez besoin. Une option commentée, comme `# SESSION_COOKIE_SECURE=auto`, indique sa valeur par défaut : retirez le `#` uniquement pour changer la valeur. Les noms sont sensibles à la casse.

3. Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

---

## ✏️ Options principales {: #main-options }

**Où** : dans le `.env` de LibreFolio, ou dans l'environnement du conteneur (bloc `environment:` de `docker-compose.yml`). Redémarrez ensuite LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

Une valeur du mauvais type ou hors plage arrête le serveur au démarrage avec une erreur. Les exceptions sont indiquées sous chaque option, avec ce qui apparaît dans le journal.

| Page | Options |
| --- | --- |
| [Serveur, données et journaux](server.md) | [`PORT`](server.md#port), [`TEST_PORT`](server.md#test-port), [`LIBREFOLIO_DATA_DIR`](server.md#librefolio-data-dir), [`LIBREFOLIO_WORK_DIR`](server.md#librefolio-work-dir), [`LIBREFOLIO_CACHE_DIR`](server.md#librefolio-cache-dir), [`SQLITE_TMPDIR`](server.md#sqlite-tmpdir), [`LOG_LEVEL`](server.md#log-level), [`PREVIEW_CACHE_MAX_MB`](server.md#preview-cache-max-mb), [`LIBREFOLIO_AI_EXPORT_PROCESSES`](server.md#librefolio-ai-export-processes) |
| [Sessions de connexion et proxys inverses](sessions.md) | [`JWT_SECRET`](sessions.md#jwt-secret), [`SESSION_COOKIE_SECURE`](sessions.md#session-cookie-secure), [`LIBREFOLIO_CLIENT_IP_HEADER`](sessions.md#librefolio-client-ip-header) |
| [Protections du navigateur et documentation de l'API](protections.md) | [`LIBREFOLIO_FRAME_PROTECTION`](protections.md#librefolio-frame-protection), [`LIBREFOLIO_FRAME_ANCESTORS`](protections.md#librefolio-frame-ancestors), [`LIBREFOLIO_CSP_REPORT_ONLY`](protections.md#librefolio-csp-report-only), [`LIBREFOLIO_API_DOCS`](protections.md#librefolio-api-docs) |
| [Liens de l'instance : assistance, conditions d'utilisation, confidentialité](instance_links.md) | [`LIBREFOLIO_SUPPORT_URL`](instance_links.md#librefolio-support-url), [`LIBREFOLIO_TOS_URL`](instance_links.md#librefolio-tos-url), [`LIBREFOLIO_PRIVACY_URL`](instance_links.md#librefolio-privacy-url) |
| [Sauvegarde et espace](backup_space.md) | [`LIBREFOLIO_BACKUP_MAX_UPLOAD_MB`](backup_space.md#librefolio-backup-max-upload-mb), [`LIBREFOLIO_BACKUP_MAX_RESTORE_MB`](backup_space.md#librefolio-backup-max-restore-mb), [`LIBREFOLIO_BACKUP_RECIPIENTS`](backup_space.md#librefolio-backup-recipients), [`LIBREFOLIO_STORAGE_LIMIT_MB`](backup_space.md#librefolio-storage-limit-mb) |
| [Fournisseurs de prix et imports de courtiers](providers.md) | [`LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS`](providers.md#librefolio-provider-cooldown-base-seconds), [`LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS`](providers.md#librefolio-provider-cooldown-max-seconds), [`LIBREFOLIO_PROBE_RATE_LIMIT`](providers.md#librefolio-probe-rate-limit), [`LIBREFOLIO_BRIM_PREWARM`](providers.md#librefolio-brim-prewarm) |
| [E-mail](email.md) | `LIBREFOLIO_SMTP_*` et `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` : le serveur SMTP, son identifiant de connexion, l'expéditeur, les limites horaires |
| [Workers du moteur de risque — réglage avancé](risk_workers.md) | [`RISK_SIMULATION_WORKERS`](risk_workers.md#risk-simulation-workers), [`RISK_OPTIMIZATION_WORKERS`](risk_workers.md#risk-simulation-workers), [`RISK_SIMULATION_QUEUE_CAPACITY`](risk_workers.md#risk-simulation-queue-capacity), [`RISK_OPTIMIZATION_QUEUE_CAPACITY`](risk_workers.md#risk-simulation-queue-capacity), [`RISK_SIMULATION_TIMEOUT_SECONDS`](risk_workers.md#risk-simulation-timeout-seconds), [`RISK_OPTIMIZATION_TIMEOUT_SECONDS`](risk_workers.md#risk-simulation-timeout-seconds), [`RISK_SIMULATION_IDLE_TIMEOUT_SECONDS`](risk_workers.md#risk-simulation-idle-timeout-seconds), [`RISK_OPTIMIZATION_IDLE_TIMEOUT_SECONDS`](risk_workers.md#risk-simulation-idle-timeout-seconds) |

Une ligne `PORTFOLIO_BASE_CURRENCY` dans le fichier `.env` est ignorée : les nouveaux utilisateurs partent de la **Devise par défaut** dans les [Paramètres globaux](../settings/index.md).

Les variables que `./dev.py` et Docker Compose définissent pour vous : [Paramètres définis par les outils](tool_parameters.md).

---

## 🔝 Quelle valeur l'emporte {: #which-value-wins }

De la priorité la plus élevée à la plus faible :

1. Les options `--host`, `--port` et `--data-dir` de `./dev.py server`.
2. Les variables définies dans le shell.
3. Le fichier `.env`.
4. Les valeurs par défaut listées sur cette page.

Avec Docker Compose, le bloc `environment:` de `docker-compose.yml` l'emporte sur `.env` : il fixe `HOST`, `LIBREFOLIO_DATA_DIR` et, à l'intérieur du conteneur, `PORT=6040` (votre `PORT` définit toujours le port de l'hôte). Voir [Docker avancé](../docker_advanced/compose.md#resolution-priority).

Pour un [paramètre de plugin](../configuration_secrets/plugin_settings.md#plugin-settings), de la priorité la plus élevée à la plus faible :

1. Sa variable : `LIBREFOLIO_PLUGIN_…` avant l'autre nom que le plugin utilise pour elle, et chacune avant sa forme `_FILE`.
2. La valeur enregistrée dans LibreFolio.
3. La valeur par défaut du plugin.

Une variable dont la valeur est incorrecte l'emporte quand même et laisse le plugin non configuré. Un paramètre personnel n'a pas de variable : la valeur enregistrée par l'utilisateur, puis la valeur par défaut.

---

## 📂 Où vont les données {: #where-the-data-goes }

- **Production** : `backend/data/prod/`, ou `LIBREFOLIO_DATA_DIR`. Il contient la base de données (`sqlite/app.db`), `custom-uploads/`, `broker_reports/`, `logs/` et, une fois que LibreFolio a créé la [clé d'instance](../configuration_secrets/instance_key.md#instance-key), `secrets/`.
- **Test** : `backend/data/test/`, ou `LIBREFOLIO_TEST_DATA_DIR`. Même organisation, tenue à l'écart.
- **Travail et cache** : en dehors du répertoire de données, dans le dossier temporaire du système, ou `LIBREFOLIO_WORK_DIR` et `LIBREFOLIO_CACHE_DIR`.

[Structure du système de fichiers](../filesystem.md) détaille chaque dossier et comment le sauvegarder.

---

## 🔗 Voir aussi {: #related }

- 📄 **[Configuration : secrets et paramètres des plugins](../configuration_secrets/index.md)** — Secrets, paramètres des plugins
- 📄 **[Configuration : contrôles et protections](../configuration_security/index.md)** — Contrôles au démarrage, protections du navigateur, arrêt du serveur
- 📄 **[Configuration : comptes et recherche d'actifs](../configuration_accounts/index.md)** — Comptes et inscriptions, l'ordre des fournisseurs de prix dans la recherche, facultatif : recherche web pour les nouveaux actifs
- ⚙️ **[Paramètres globaux](../settings/index.md)** — Options modifiées depuis l'application
- 🐳 **[Docker avancé](../docker_advanced/index.md)** — Fichier Compose, volumes, ID d'utilisateur et de groupe
- 🧑‍💻 Pour les développeurs : **[Système de paramètres](../../developer/architecture/settings/index.md)** — Comment ces valeurs sont chargées
- 🔒 Pour les développeurs : **[Architecture de sécurité](../../developer/architecture/security/index.md)** — Secrets, clé d'instance, contrôles au démarrage et limite des connexions échouées
- 🧩 Pour les développeurs : **[Paramètres des plugins](../../developer/architecture/patterns/plugin_settings/index.md)** — Comment les plugins déclarent des paramètres et comment les secrets sont protégés
