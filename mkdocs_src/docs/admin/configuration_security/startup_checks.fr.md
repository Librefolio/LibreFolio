# 🩺 Vérifications au démarrage {: #startup-checks }

Juste après la ligne `Starting LibreFolio`, le serveur vérifie sa propre configuration sans rien modifier.

**Où les lire :**

| Où | Comment |
| --- | --- |
| Le journal du serveur | Une ligne par constat, au niveau correspondant, avec le nom de la vérification dans `check` (par exemple `platform.jwt_secret`). |
| **Paramètres › Administration › Sécurité** (administrateurs uniquement) | Les mêmes vérifications, dans la langue de l'application ; un nombre sur l'onglet compte les erreurs et les avertissements. Une fois que vous avez corrigé et redémarré, cliquez sur **Vérifier à nouveau** ([Sécurité](../settings/security_tab.md#security-tab)). |

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="security" alt="L'onglet Sécurité : les constats des vérifications, les plus graves en premier, chacun avec son lien vers le Guide, puis la liste repliée des vérifications réussies"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Où les corriger :** sauf indication contraire du tableau, dans le **fichier `.env`** de LibreFolio.
Redémarrez ensuite LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

| Niveau | Ce que dit le journal (`check`) | Où | Que faire |
| --- | --- | --- | --- |
| ℹ️ `info` | `The session key is random: every restart signs everyone out. To stay signed in, set JWT_SECRET.` | `.env` | Rien, si déconnecter tout le monde à chaque redémarrage vous convient. Sinon, définissez `JWT_SECRET` : [Garder les utilisateurs connectés](../index.md#session-persistence). |
| ⚠️ `warning` | `The session signing key from JWT_SECRET is … characters long: use at least 32 random characters` (ou `from JWT_SECRET_FILE (<path>)`) | `.env`, ou le fichier que nomme la ligne | Générez une clé d'au moins 32 caractères aléatoires, comme dans [Garder les utilisateurs connectés](../index.md#session-persistence), et placez-la là où l'indique la ligne. |
| ⚠️ `warning` | `Set both directly and through a *_FILE variable: …` | `.env` | Pour chaque secret listé, ne gardez qu'un seul des deux : la variable elle-même l'emporte, le fichier est ignoré. |
| ❌ `error` | `The instance key cannot be used: …`, se terminant par `cannot be reached (Permission denied)` ou `cannot be read (…)` | Ligne de commande, sur le serveur : le dossier `secrets/` et `instance.key` | Ils appartiennent à un autre utilisateur, ou leurs permissions empêchent LibreFolio d'y accéder. Rendez-les tous deux à l'utilisateur qui exécute LibreFolio (`chown`), puis `chmod 700` sur le dossier et `chmod 600` sur le fichier. Ne remplacez jamais la clé par une nouvelle. Le serveur démarre quand même. |
| ❌ `error` | `The instance key cannot be used: …`, avec une autre raison, par exemple `is empty or blank` | Le fichier `secrets/instance.key` | Il est endommagé : restaurez-le depuis une sauvegarde, ne le remplacez jamais par une nouvelle clé. Le serveur démarre quand même. |
| ⚠️ `warning` | `… is open to other users (…): the folder should be 0700 and the file 0600` | Ligne de commande, sur le serveur | `chmod 700` sur le dossier `secrets/`, `chmod 600` sur `instance.key`. |
| ⚠️ `warning` | `SESSION_COOKIE_SECURE=never: the session cookie is sent over plain HTTP too; prefer auto` | `.env` | Revenez à `auto`, sauf si vous avez vraiment besoin de `never` : [`SESSION_COOKIE_SECURE`](../configuration/sessions.md#session-cookie-secure). |
| ⚠️ `warning` | `Requests come through a reverse proxy that LibreFolio does not trust: the limits per client address skip them. …` (`platform.client_address` ; celui-ci arrive plus tard, à la première requête de ce genre, avec les noms des en-têtes) | `.env` | Listez le proxy dans `FORWARDED_ALLOW_IPS`, ou indiquez son en-tête dans `LIBREFOLIO_CLIENT_IP_HEADER` : [Quand LibreFolio ne fait pas confiance à votre proxy](../connection_proxy/untrusted_proxy.md#untrusted-proxy). |
| ℹ️ `info` | `Forwarding headers from a public address were ignored: …` (`platform.client_address` ; aussi à la première requête de ce genre) | `.env` | Rien, sauf si un proxy sur une adresse publique transmet les requêtes : listez-le alors dans `FORWARDED_ALLOW_IPS` ([L’adresse du visiteur](../connection_proxy/visitor_address.md#client-address)). |
| ℹ️ `info` | `LIBREFOLIO_FRAME_PROTECTION is off: any site can show LibreFolio in a frame` (`platform.frame_protection`) | `.env` | Retirez la variable, et listez plutôt les pages qui peuvent afficher LibreFolio dans un cadre : [Protection des cadres](frame_protection.md#frame-protection). |
| ⚠️ `warning` | `LIBREFOLIO_FRAME_PROTECTION is off: LIBREFOLIO_FRAME_ANCESTORS has no effect, and any site can show LibreFolio in a frame` (`platform.frame_protection`) | `.env` | Retirez `LIBREFOLIO_FRAME_PROTECTION=false`, pour que seules les pages de votre liste puissent l'afficher dans un cadre : [Désactiver la protection](frame_protection.md#frame-protection-off). |
| ℹ️ `info` | `The log level is DEBUG: the log records operational detail; …` (ou `TRACE`) | `.env` | Revenez à `INFO` une fois le dépannage terminé. |
| ❌ `error` | `LIBREFOLIO_TEST_MODE is on outside a test lane: test-only providers are served, the data are kept in the test data directory <path> and .env is not read; unset it on a production instance` (`platform.test_mode`) | L'environnement du serveur, pas `.env` : cherchez d'où il vient, par exemple une unité de service | Retirez `LIBREFOLIO_TEST_MODE`, ou mettez-le à `0`, puis redémarrez. Le mode test est réservé aux tests propres à LibreFolio (`./dev.py test`, `./dev.py server --test`), qui l'activent et le désactivent d'eux-mêmes. D'ici là, le serveur travaille sur le dossier que nomme la ligne, pas sur votre [répertoire de données](../filesystem.md) : ce que vous saisissez entre-temps y est enregistré. |
| ❌ `error` | `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB cannot be used: expected a whole number of megabytes, 0 for no limit; restore uploads answer 503 until it is fixed` (`backup.upload_limit`) | `.env` | Un nombre entier de mégaoctets, `0` pour aucune limite, ou retirez la variable ([La limite de téléversement d'une restauration](../backup_restore/restore_limits.md#restore-upload-limit)). D'ici là, Paramètres › Administration › Sauvegarde ne peut pas téléverser d'archive à restaurer ; la ligne de commande en restaure toujours une. Le serveur démarre quand même. |
| ❌ `error` | `LIBREFOLIO_BACKUP_MAX_RESTORE_MB cannot be used: expected a whole number of megabytes, 0 for no limit; restore checks answer 503 until it is fixed` (`backup.restore_limit`) | `.env` | Comme ci-dessus, dans la variable que nomme la ligne. D'ici là, toute vérification d'une restauration est refusée avec `backup_restore_unavailable`, depuis Paramètres › Administration › Sauvegarde et depuis la ligne de commande, où `LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0` devant `backup restore` lève la limite pour cette commande. Le serveur démarre quand même. |
| ❌ `error` | `LIBREFOLIO_BACKUP_RECIPIENTS: item 2 is not an age recipient: …; the hosting panel's backups answer 503 until it is fixed` (ou `expected at most 2 recipients`, `repeats an earlier recipient`) (`backup.recipients`) | `.env` | Une ou deux clés publiques `age1…`, séparées par des virgules, telles que les fournit `backup keygen` ([Sauvegardes scellées](../backup_sealed.md#sealed)). Le serveur démarre quand même. |
| ⚠️ `warning` | `LIBREFOLIO_LOGIN_LIMIT=off: failed sign-ins are not limited; turn it back on unless this is a test instance` (`accounts.login_limit`) | `.env` | Rien, sur une instance réservée aux tests. Sinon, retirez la variable, ou mettez-la à `on` : [Connexions échouées](../configuration_accounts/login_limit.md#login-limit). |
| ❌ `error` | `LIBREFOLIO_SMTP_… cannot be used (SMTP_…): email stays off until it is fixed` (`email.smtp`) | `.env`, la variable que nomme la ligne | Seul l'e-mail est désactivé, rien d'autre. Ce que signifie chaque code : [Problèmes de configuration](../email_troubleshooting/configuration.md#configuration-problems). Le serveur démarre quand même. |
| ⚠️ `warning` | `LIBREFOLIO_SMTP_TLS=none with …: emails, their links and the SMTP password travel unencrypted; use starttls or tls` | `.env` | `LIBREFOLIO_SMTP_TLS=starttls` ou `tls`, ou envoyez via un relais de votre propre réseau : [Notes de sécurité](../email_troubleshooting/security.md#security). |
| ℹ️ `info` | `LIBREFOLIO_PUBLIC_URL is not set: emails work, but none with a link (forgotten password, invitation, reset) can go out` (`email.links`) | `.env` | Rien, si aucun lien ne doit partir par e-mail. Sinon, mettez `LIBREFOLIO_PUBLIC_URL` à l'adresse à laquelle vos utilisateurs ouvrent LibreFolio ([Comptes et inscriptions](../configuration_accounts/sign_ups.md#accounts), [E-mail](../email/index.md)). |
| ⚠️ `warning` | `LIBREFOLIO_PUBLIC_URL cannot start a link (it needs http:// or https:// and a host, with no user name, password, ? or #): no email with a link (forgotten password, invitation, reset) can go out` (`email.links`) | `.env` | Écrivez l'adresse avec `http://` ou `https://` et un nom d'hôte, sans nom d'utilisateur, mot de passe, `?` ni `#`, par exemple `https://librefolio.example.com` ([E-mail](../email/index.md)). |
| ❌ `error` | `Stored plugin secrets that the instance key cannot read: <N>. Enter them again in the plugin settings, or restore the instance key they were saved with` (`platform.plugin_secrets` ; celle-ci intervient plus tard, une fois la base de données prête) | `secrets/instance.key` ou `LIBREFOLIO_INSTANCE_KEY` ; seulement en dernier recours **Paramètres › Plugins** | La clé d'instance a changé après l'enregistrement de ces [secrets de plugin](../configuration_secrets/plugin_settings.md#plugin-secrets) : procédure ci-dessous. Le serveur démarre quand même. |

??? note "🔑 Secrets de plugin illisibles : remettre l'ancienne clé"

    Causes : un `secrets/instance.key` perdu que LibreFolio a remplacé par une nouvelle clé, des données restaurées
    sans leur `secrets/`, ou un autre `LIBREFOLIO_INSTANCE_KEY`.

    Si le journal indique aussi `The instance key cannot be used: …`, corrigez cela d'abord (tableau ci-dessus).

    1. **Avez-vous encore l'ancienne clé ?** Votre copie de `secrets/instance.key`, sauvegardée avec le répertoire de
       données comme l'explique [La clé d'instance](../configuration_secrets/instance_key.md#instance-key), ou l'ancienne valeur de la
       variable. Une archive en clair créée avec **Sauvegarder l'instance** omet la clé ; une archive
       [sécurisée](../backup_restore/secure.md#secure) transporte la clé générée par LibreFolio, et sa restauration rechiffre
       ces secrets.
    2. **Arrêtez LibreFolio**, mettez l'ancienne clé à la place de la nouvelle, puis redémarrez.
       Les secrets sont de nouveau lisibles.

    !!! warning "⚠️ Avant que quiconque ne saisisse à nouveau un secret"

        Un secret saisi à nouveau est enregistré sous la nouvelle clé, et devient illisible une fois l'ancienne
        rétablie.

    Seulement si l'ancienne clé est perdue : saisissez à nouveau les secrets dans **Paramètres › Plugins**. À partir
    de là, la clé à sauvegarder est la nouvelle.

    Les secrets personnels ne sont pas comptés : chaque utilisateur voit les siens dans son propre onglet.

**Erreurs qui empêchent le démarrage.** Le serveur ne démarre pas, et l'erreur figure dans la sortie console (avec
Docker, `docker compose logs librefolio`) : elle nomme la variable et, lorsqu'il y en a un, le fichier, jamais le
secret. Corrigez-la, puis redémarrez.

| Cause | Où |
| --- | --- |
| Un `JWT_SECRET_FILE` ou un `LIBREFOLIO_INSTANCE_KEY_FILE` qui ne peut pas fournir son secret | Le fichier vers lequel pointe la variable ([Secrets dans des fichiers](../configuration_secrets/secrets.md#secret-files)) |
| Une clé d'instance de votre cru de moins de 32 caractères | `.env`, `LIBREFOLIO_INSTANCE_KEY` |
| Un `LIBREFOLIO_LOGIN_LIMIT` autre que `on` ou `off` | `.env` ([Connexions échouées](../configuration_accounts/login_limit.md#login-limit)) |
| Une variable `LIBREFOLIO_OIDC_…` inutilisable, ou `LIBREFOLIO_OIDC_ISSUER` sans `LIBREFOLIO_OIDC_CLIENT_ID` ou sans `LIBREFOLIO_PUBLIC_URL` utilisable | `.env` ([SSO : les variables](../configuration_accounts/sso.md#variables)) |
| Un `LIBREFOLIO_PASSWORD_LOGIN` autre que `on`, `admins` ou `off` ; `admins` ou `off` sans fournisseur de connexion ; `off` sur une instance gérée | `.env` ([`LIBREFOLIO_PASSWORD_LOGIN`](../configuration_accounts/password_login.md#librefolio-password-login)) |
| Un dossier de travail ou de cache qui est un lien, appartient à un autre utilisateur, peut être lu par d'autres, se trouve dans le répertoire de données ou n'est pas un chemin absolu | `.env`, `LIBREFOLIO_WORK_DIR` ou `LIBREFOLIO_CACHE_DIR` ([Serveur, données et journaux](../configuration/server.md#librefolio-work-dir)) |
