# 🛠️ Outils en ligne de commande

`dev.py` exécute les tâches d’administration : démarrer le serveur, gérer les utilisateurs et les invitations, maintenir la base de données, sauvegarder l’instance. Chaque section indique **où** exécuter la commande et quand le serveur doit être arrêté.

!!! tip "Où exécuter les commandes"

    | Installation | Où | Forme de la commande |
    | --- | --- | --- |
    | **Sur l’hôte** | Terminal sur le serveur, dans le dossier LibreFolio (la racine du projet), environnement Pipenv | `pipenv run ./dev.py <command>` — ou `./dev.py <command>` après `pipenv shell` |
    | **Docker, serveur en cours d’exécution** | Terminal sur l’hôte, dans le dossier de `docker-compose.yml` | `docker compose exec librefolio python dev.py <command>` |
    | **Docker, serveur arrêté** | Même terminal | `docker compose stop librefolio`, puis `docker compose run --rm librefolio python dev.py <command>` (conteneur ponctuel), puis `docker compose start librefolio` |

    - Il n’y a pas de `pipenv run` dans le conteneur : l’image installe les dépendances globalement.
    - `docker compose exec` exécute la commande en tant que root. Depuis une copie des sources, `./dev.py docker exec <command>` l’exécute à la place en tant qu’utilisateur du serveur ([détails](docker_advanced.md#docker-exec)).
    - Les commandes `user`, `db current`, `db check`, `db currencies`, `backup create`, `backup inspect`, `backup restore`, `backup decrypt` et `backup pending` fonctionnent dans l’image ([Sauvegarder avec Docker](cli_backup/docker.md#backup-docker)). `db upgrade` et `db downgrade` nécessitent l’arrêt du serveur, donc la troisième forme ([Appliquer les migrations](#apply-migrations)). Les commandes de développement telles que `test` ne font pas partie de l’image.

!!! info "📚 Ce guide est réparti sur plusieurs pages"

    Outre cette page : [Outils d’administration en ligne de commande : sauvegardes](cli_backup/index.md).

---

## 🖥️ Démarrer le serveur {: #start-the-server }

**Sur l’hôte**, dans le terminal du serveur, dossier LibreFolio. Dans Docker, le serveur est le processus principal du conteneur : `docker compose up -d` le démarre.

```bash
# Démarrage standard, un worker
pipenv run ./dev.py server

# Dimensionner les workers selon les CPU (`auto` et `0` font la même chose)
pipenv run ./dev.py server --workers auto

# Ou définir le nombre de workers
pipenv run ./dev.py server --workers 4

# Écouter sur un autre port (par défaut : PORT de .env, sinon 6040)
pipenv run ./dev.py server --port 8080

# Tuer ce qui occupe déjà le port, puis démarrer
pipenv run ./dev.py server --force
```

Le serveur répond sur le port choisi (`PORT` de `.env`, sinon 6040).

- 🧮 Davantage de workers servent davantage de requêtes à la fois : utilisez-les sur toute machine disposant de plus d’un CPU. `auto` démarre $\max(1,\ 2\,(n-1))$ workers sur $n$ CPU.
- ⏳ Au premier démarrage, ou lorsqu’elles sont obsolètes, le serveur construit l’interface web et cette documentation : cela prend quelques minutes. Si l’interface ne se construit pas, le serveur ne démarre pas.
- 🔑 Un redémarrage déconnecte tout le monde, sauf si `JWT_SECRET` est défini dans `.env` ([Configuration](configuration.md)).
- ⏹️ Ctrl+C arrête proprement le serveur : `dev.py` lui accorde le [délai d’arrêt](configuration_security.md#shutdown) plus 2 secondes (10 secondes par défaut), puis le termine ; un second Ctrl+C le termine immédiatement. Un SIGTERM envoyé à `dev.py` seul, par un superviseur de processus par exemple, bénéficie de la même attente : `dev.py` le transmet au serveur.

??? note "⚙️ Autres options du serveur — rarement nécessaires"

    | Option | Ce qu’elle fait |
    | --- | --- |
    | `--host HOST` | Adresse d’écoute (par défaut : `HOST` de l’environnement ou de `.env`, sinon `0.0.0.0`) |
    | `--data-dir PATH` | Un autre répertoire de données pour cette exécution, au lieu de `LIBREFOLIO_DATA_DIR` |
    | `--no-scheduler` | Démarre sans les synchronisations planifiées des prix et des taux de change |
    | `--rebuild`, `-r` | Reconstruit l’interface web même lorsqu’elle semble à jour |
    | `--debug`, `-d` | Journaux `DEBUG`, une construction de débogage de l’interface web et des pages de documentation de l’API (`/api/v1/docs`, `/api/v1/redoc`), sinon désactivé |

    Formes courtes : `-w` pour `--workers`, `-p` pour `--port`, `-f` pour `--force`. `--test`, `--coverage` et `--no-reload` sont des options de développement : `pipenv run ./dev.py server --help` les liste toutes.

---

## 👤 Gérer les utilisateurs

**Sur l’hôte** ou **dans Docker avec le serveur en cours d’exécution** (première ou deuxième forme du tableau ci-dessus) : ces commandes écrivent directement dans la base de données, elles fonctionnent donc aussi pendant que le serveur est en cours d’exécution.

Dans l’application, les administrateurs gèrent les comptes et les invitations dans **Paramètres › Administration › Utilisateurs** ([Utilisateurs et invitations](users.md)). La ligne de commande sert pour un serveur sans navigateur, ou pour dépasser la [limite d’utilisateurs](configuration_accounts.md#user-limit).

### ➕ Créer et lister les utilisateurs

```bash
# Créer un compte administrateur
pipenv run ./dev.py user create <username> <email> <password>

# Créer un compte ordinaire
pipenv run ./dev.py user create <username> <email> <password> --role user

# Lister tous les utilisateurs : ID, nom d’utilisateur, e-mail, actif, administrateur
pipenv run ./dev.py user list
```

`user list` affiche, pour chaque compte : ID, nom d’utilisateur, e-mail, actif, administrateur.

- 👑 `user create` crée un **administrateur** ; avec `--role user`, un compte ordinaire. Les personnes peuvent aussi s’inscrire elles-mêmes : **S’inscrire ici** sur la page de connexion tant que **Inscription** est **Ouverte** (sur une nouvelle instance, également jusqu’à ce que le premier compte existe), ou avec un [lien d’invitation](#invite) ([Qui peut s’inscrire](settings.md#registration)).
- 🔒 Mot de passe : mêmes règles que dans l’application et l’API. Au moins 8 caractères, avec une lettre majuscule, une lettre minuscule, un chiffre et un symbole. Les lettres et les chiffres de tout alphabet comptent (`É`, `é`) ; un symbole est tout caractère qui n’est ni une lettre, ni un chiffre, ni un espace (`!`, `_`, `€`). Un mot de passe invalide ne change rien : la commande affiche `Password does not meet security requirements:` et une ligne par règle non respectée, en commençant par le code de la règle (`digit: the password must contain a digit`), puis quitte avec le code de sortie `1`.
- 🔤 Nom d’utilisateur : 3 à 50 caractères, sans `@` (à la connexion, tout ce qui contient `@` est lu comme une adresse e-mail). Les espaces, les lettres accentuées, `.`, `_`, `-`, `+` sont acceptés. Erreurs, chacune avec le code de sortie `1` et sans rien modifier : `A username cannot contain @: the sign-in reads it as an email address` ; `A username must be 3 to 50 characters long` ; `Username already taken` ; `Email already registered` si un autre compte a cette adresse, ou si l’adresse est le nom d’utilisateur d’un autre compte ([`user set-email`](#set-email)), quelles que soient les majuscules.
- 📏 À la [limite d’utilisateurs](configuration_accounts.md#user-limit), `user create` avertit `The instance is at its limit (LIBREFOLIO_MAX_USERS: 5 of 5 places taken): the command line creates the account anyway`, puis crée le compte : la ligne de commande est le moyen de dépasser la limite.

### ✉️ Inviter une personne {: #invite }

```bash
# Un lien d’invitation pour un compte ordinaire
pipenv run ./dev.py user invite

# Une invitation pour un administrateur, avec une note indiquant à qui elle est destinée
pipenv run ./dev.py user invite --admin --email anna@example.com
```

La commande affiche un lien qui fonctionne une seule fois, pendant 7 jours : envoyez-le à la personne, qui l’ouvre et crée son propre compte avec le nom d’utilisateur, l’adresse e-mail et le mot de passe de son choix ([ce qu’elle voit](../user/getting-started.md#invitation-link)).

- 👑 `--admin` : le nouveau compte est un administrateur ; sans cette option, un compte ordinaire.
- ✉️ `--email` : sert uniquement à indiquer à qui l’invitation est destinée ; la personne peut s’inscrire avec une autre adresse.
- 🌐 Avec [`LIBREFOLIO_PUBLIC_URL`](configuration_accounts.md#accounts) définie, le lien est complet (`https://librefolio.example.com/invite#token=…`). Sans elle, la commande affiche uniquement le chemin, `/invite#token=…`, et rappelle qu’il faut placer l’adresse du serveur devant (`http://192.168.1.10:6040`). Si la variable est définie mais ne correspond pas à une adresse `http://` ou `https://`, le rappel indique `LIBREFOLIO_PUBLIC_URL is not valid (…)`, avec la raison. Cela vaut pour tous les liens de cette page.
- 🔒 La partie secrète vient après `#` : les navigateurs ne l’envoient jamais au serveur, elle n’apparaît donc pas dans les journaux du serveur ni du proxy. Envoyez le lien dans son intégralité.
- 🚪 Les invitations fonctionnent avec **Inscription** **Ouverte** ou **Sur invitation**. Avec **Fermée**, la commande s’arrête avec `Registration is disabled: invitations cannot be created` et quitte avec le code de sortie `1` ; les liens déjà envoyés ne fonctionnent pas non plus.
- 📏 Une invitation occupe une place de la [limite d’utilisateurs](configuration_accounts.md#user-limit) jusqu’à ce qu’elle soit utilisée, révoquée ou expirée. À la limite, la commande avertit, puis crée quand même l’invitation.
- ⏳ Aucune commande n’annule une invitation : un lien que personne n’a utilisé expire après 7 jours. Pour l’annuler plus tôt, utilisez **Révoquer** dans l’onglet [Utilisateurs](users.md#account-links), ou passez par l’API : `GET /api/v1/users/account-links` liste tous les liens de compte avec leur état, `DELETE /api/v1/users/account-links/<id>` révoque un lien ouvert.

### 🔑 Réinitialiser un mot de passe ou verrouiller un compte {: #reset-a-password-or-lock-an-account }

```bash
# Définir un nouveau mot de passe (mêmes règles que ci-dessus)
pipenv run ./dev.py user reset <username> <new_password>

# Verrouiller un compte, puis le réautoriser
pipenv run ./dev.py user deactivate <username>
pipenv run ./dev.py user activate <username>
```

`reset` change le mot de passe immédiatement ; `deactivate` refuse le compte à partir de sa requête suivante.

- ⏱️ `reset` met fin aux sessions ouvertes : chaque appareil est déconnecté à sa requête suivante. Pour verrouiller définitivement quelqu’un, `deactivate` : réactiver le compte ne rétablit pas ses anciennes sessions.
- 🔗 `reset` annule aussi tout [lien de réinitialisation](#reset-link) encore ouvert pour le compte, quel qu’en soit le créateur.
- 👑 `deactivate` refuse le dernier administrateur actif : `User '<username>' is the last active administrator: promote or activate another administrator first`, code de sortie `1`.
- 📏 À la [limite d’utilisateurs](configuration_accounts.md#user-limit), `activate` sur un compte désactivé avertit `… the command line reactivates the account anyway`, puis le réactive. Aucun avertissement pour un compte qui occupe déjà sa place : un compte en attente de son e-mail avec un lien actif, ou l’administrateur initial en attente de son lien de configuration.
- 📬 Lorsque la vérification par e-mail est activée, `activate` fait entrer immédiatement un compte en attente de son e-mail et `deactivate` met fin à l’attente : dans les deux cas, ses liens de vérification cessent de fonctionner (*Vérification par e-mail* dans [E-mail](email.md)).
- 🏁 Sur l’[administrateur initial](configuration_accounts.md#initial-admin) encore en attente de son lien de configuration, `reset` et `activate` le configurent sans le lien et mettent définitivement fin à l’attente : ses liens de configuration sont invalidés, y compris celui de `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`, et ni [`user setup-link`](#setup-link) ni un nouveau `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` ne lui en donne un autre. `activate` seul laisse un compte actif dont personne ne connaît le mot de passe, jusqu’à ce que `reset` ou un [lien de réinitialisation](#reset-link) lui en donne un ; `reset` seul le laisse inactif, jusqu’à ce que vous interveniez avec `activate`.
- 🚫 Sur ce même administrateur en attente, `deactivate` ne configure rien : il annule le lien de configuration, comme le fait **Annuler le lien de configuration** dans [Utilisateurs et invitations](users.md#cancel-setup). Il affiche `✅ User '<username>' deactivated` ; tous les liens de configuration du compte sont invalidés, y compris celui de `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`, et le compte continue d’attendre : [`user setup-link`](#setup-link) lui en redonne un, tout comme un **nouveau** `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` au démarrage suivant. En revanche, le même jeton ne lui en redonne pas lors d’un redémarrage : l’instance l’a déjà vu.
- 💬 L’écran **Mot de passe oublié ?** de l’application affiche cette commande pour les deux installations : pour Docker, la ligne `docker compose exec librefolio sh -c 'exec gosu …' sh user reset …` (celle de [`docker exec`](docker_advanced.md#docker-exec), exécutée en tant qu’utilisateur du serveur, et non root) ; pour l’hôte, `./dev.py user reset …`, après `pipenv shell` ou avec `pipenv run` devant. Lorsque l’instance peut envoyer un lien de réinitialisation par e-mail, l’écran n’affiche que le formulaire d’e-mail, sans les commandes ([Mots de passe oubliés](email_flows.md#forgot-password)).

### 🔗 Envoyer un lien de réinitialisation de mot de passe {: #reset-link }

```bash
pipenv run ./dev.py user reset-link <username>
```

La commande affiche un lien : la personne l’ouvre et choisit elle-même le nouveau mot de passe, au lieu de recevoir celui que vous avez choisi avec `user reset` ([ce qu’elle voit](../user/getting-started.md#password-reset-link)).

- ⏱️ Le lien fonctionne une seule fois, pendant 30 minutes. Un nouveau lien pour le même compte annule les précédents ; un changement du mot de passe ou de l’adresse e-mail du compte — dans le profil de l’utilisateur, ou avec `user reset` ou `user set-email` — les annule tous.
- 🚪 Une fois le nouveau mot de passe défini, chaque appareil connecté est déconnecté, comme avec `user reset`. La création du lien ne déconnecte personne.
- 🌐 Lien complet avec `LIBREFOLIO_PUBLIC_URL`, chemin seul (`/reset-password#token=…`) sans elle ([comme pour les invitations](#invite)).

### 🔁 Un nouveau lien de configuration pour l’administrateur initial {: #setup-link }

```bash
pipenv run ./dev.py user setup-link
```

La commande affiche un nouveau lien de configuration pour l’administrateur créé à partir de `LIBREFOLIO_ADMIN_EMAIL` au premier démarrage ([L’administrateur initial](configuration_accounts.md#initial-admin)), tant que personne n’a utilisé le sien : la personne l’ouvre, choisit le mot de passe et est connectée. Utilisez cette commande lorsque le lien a expiré, a été perdu ou a été annulé.

- ⏱️ Le lien fonctionne une seule fois, pendant 72 heures. Les liens de configuration précédents sont invalidés, y compris celui de `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`.
- 🚫 Après une annulation — **Annuler le lien de configuration** dans [Utilisateurs et invitations](users.md#cancel-setup), ou `user deactivate` sur l’administrateur en attente — l’administrateur attend toujours : cette commande lui donne un nouveau lien.
- 📮 Après une nouvelle adresse pour l’administrateur en attente — `LIBREFOLIO_ADMIN_EMAIL` modifiée avant un redémarrage, ou [`user set-email`](#set-email) — ses liens, envoyés à l’ancienne adresse, sont invalidés : cette commande lui donne un lien pour la nouvelle. La même adresse avec d’autres majuscules parmi les lettres A-Z ne constitue pas un changement : le lien continue de fonctionner.
- 🔚 S’il a été configuré d’une autre manière — `user activate`, ou un mot de passe issu de `user reset` ou d’un [lien de réinitialisation](#reset-link) —, l’administrateur n’attend plus : ses liens sont invalidés définitivement et la commande s’arrête avec l’erreur ci-dessous.
- 🌐 Lien complet avec `LIBREFOLIO_PUBLIC_URL`, chemin seul (`/setup#token=…`) sans elle ([comme pour les invitations](#invite)).
- 📧 La commande affiche uniquement le lien : elle n’envoie aucun e-mail.
- ❌ Sans administrateur en attente, la commande s’arrête avec `No administrator account is waiting for its setup link` et quitte avec le code de sortie `1`. De même si l’administrateur termine la configuration pendant que la commande s’exécute : la commande vérifie à nouveau juste avant d’émettre le lien et n’en donne aucun à un compte déjà configuré.

### 📧 Changer l’adresse e-mail d’un compte {: #set-email }

```bash
pipenv run ./dev.py user set-email <username> <new_email>
```

Le même changement que celui effectué en saisissant une nouvelle adresse e-mail dans le [Profil](../user/settings/profile.md#email-change) de l’utilisateur, sans son mot de passe : pour une personne qui ne peut pas changer elle-même son adresse, ou pour séparer deux comptes qui en partagent une ([ci-dessous](#email-case-conflict)).

- 🔤 Une adresse n’appartient qu’à un seul compte, quelles que soient les majuscules : `Anna@example.com` et `anna@example.com` sont la même adresse. Seules les lettres A-Z sont comparées ainsi, pas les lettres accentuées : `Émile@example.com` et `émile@example.com` sont deux adresses différentes.
- 🚪 Une nouvelle adresse déconnecte le compte de tous les appareils, annule tous les liens de réinitialisation de mot de passe et tous les liens de changement d’adresse e-mail en attente, et est enregistrée comme non vérifiée ; le compte peut toujours se connecter. Elle ne touche pas au mot de passe. La même adresse avec d’autres majuscules change seulement son écriture : personne n’est déconnecté et elle reste vérifiée.
- 👑 Sur l’administrateur initial encore en attente de son lien de configuration, la nouvelle adresse invalide aussi ce lien : le compte attend toujours, et [`user setup-link`](#setup-link) lui en donne un nouveau. Tant que `LIBREFOLIO_ADMIN_EMAIL` est définie, chaque démarrage du serveur redonne cette adresse au compte en attente : modifiez aussi la variable, sinon le démarrage suivant rétablit l’ancienne adresse et invalide également le nouveau lien.
- ❌ Refusé, avec le code de sortie `1` et sans rien modifier : une adresse qu’un autre compte possède déjà, quelles que soient les majuscules (`Email already registered`) ; une adresse qui est le nom d’utilisateur d’un autre compte, quelles que soient les majuscules (même erreur : un compte créé par une version antérieure peut avoir un `@` dans son nom d’utilisateur, [Noms d’utilisateur avec un @](users.md#usernames-with-at), et si ce nom est devenu l’adresse de quelqu’un, la connexion, qui lit d’abord une adresse, ne trouverait plus ce compte) ; une adresse invalide (`Not an email address`) ; un nom d’utilisateur inconnu (`User '<username>' not found`). Le nom d’utilisateur du compte lui-même n’est pas un obstacle : il peut devenir son adresse.

### 🗝️ Rendre une instance gérée à son propriétaire {: #reassign-owner }

```bash
pipenv run ./dev.py user reassign-owner <username>
```

Pour une instance `managed` dont l’adresse du propriétaire a été confirmée par erreur, ou qui a été reprise : le compte `<username>` devient le propriétaire, avec l’adresse de `LIBREFOLIO_ADMIN_EMAIL`. C’est le même traitement qu’une restauration applique au compte du propriétaire.

- 👑 Le compte prend l’adresse de `LIBREFOLIO_ADMIN_EMAIL`, devient un administrateur actif et l’unique propriétaire : la marque de propriétaire de tout autre compte est effacée.
- 🔑 Son mot de passe cesse de fonctionner et ses sessions se terminent ; tous les liens du compte sont annulés, y compris les [liens de réinitialisation](#reset-link).
- 📧 Un lien de réinitialisation de mot de passe est envoyé par e-mail à cette adresse : le propriétaire l’ouvre et choisit un mot de passe. La commande n’affiche jamais le lien. Si l’e-mail ne peut pas être envoyé, le lien se trouve uniquement dans l’avertissement *Password-reset link for the instance owner* que la commande écrit dans son terminal ; transmettez-le au propriétaire, ou affichez-en un autre avec [`user reset-link`](#reset-link).
- ❌ Refusé, avec le code de sortie `1` et sans rien modifier : une instance qui n’est pas `managed` (`This instance is not managed (LIBREFOLIO_PROFILE): the command is for managed instances only`) ; `LIBREFOLIO_ADMIN_EMAIL` non définie (`LIBREFOLIO_ADMIN_EMAIL is not set: it holds the address the owner must have`) ; un nom d’utilisateur inconnu (`User '<username>' not found`) ; un autre compte qui possède déjà cette adresse, ou qui l’a comme nom d’utilisateur (`Another account already has the address of LIBREFOLIO_ADMIN_EMAIL, or has it as its username: free it first with user set-email`) : libérez-la d’abord avec [`user set-email`](#set-email).

### 👑 Accorder ou retirer les droits d’administrateur

```bash
pipenv run ./dev.py user promote <username>
pipenv run ./dev.py user demote <username>
```

Une rétrogradation déconnecte le compte de tous les appareils.

- 👑 `demote` refuse le dernier administrateur actif : `User '<username>' is the last active administrator: promote another user first`, code de sortie `1`.
- 🏁 `demote` refuse aussi l’[administrateur initial](configuration_accounts.md#initial-admin) encore en attente de son lien de configuration, qui conserve son rôle jusque-là : `User '<username>' is the initial administrator waiting for its setup: it keeps its role until then; deactivate it to cancel its setup link, or delete it from Settings › Administration › Users`, code de sortie `1`, sans rien modifier. Pour annuler son lien : `user deactivate` ([ci-dessus](#reset-a-password-or-lock-an-account)). Pour supprimer le compte : supprimez-le dans [Utilisateurs et invitations](users.md#delete), sans rétrogradation préalable. La ligne de commande ne supprime aucun compte.

### 🧭 Redémarrer les guides d’un utilisateur {: #reset-onboarding }

```bash
# Tous les guides, la configuration d’accueil incluse
pipenv run ./dev.py user reset-onboarding <username>

# Un seul guide
pipenv run ./dev.py user reset-onboarding <username> --flow intro_tour
```

La prochaine fois que l’utilisateur ouvre LibreFolio, la configuration d’accueil et les guides recommencent, comme lors de sa première visite ; les données et les préférences de l’utilisateur sont conservées. `--flow` redémarre un seul guide : `pipenv run ./dev.py user reset-onboarding --help` liste les noms (`welcome`, `intro_tour`, `import_guide`…).

---

## 🗄️ Maintenir la base de données

### ⬆️ Appliquer les migrations {: #apply-migrations }

Chaque démarrage du serveur applique lui-même les migrations en attente : vous devez rarement le faire à la main.

**Sur l’hôte**, dans le terminal du serveur, dossier LibreFolio, **avec le serveur arrêté** : `db upgrade` refuse de s’exécuter tant que le serveur répond sur le port configuré. `db current`, `db check` et `db currencies` ne changent rien et s’exécutent aussi avec le serveur démarré.

```bash
# Appliquer les migrations en attente
pipenv run ./dev.py db upgrade

# Afficher la migration à laquelle se trouve la base de données
pipenv run ./dev.py db current

# Rechercher les contraintes CHECK manquantes : ne change rien, quitte avec le code de sortie 1 s’il y en a
pipenv run ./dev.py db check

# Vérifier que le fichier n’est pas endommagé, comme une restauration vérifie une archive (intégrité, clés étrangères,
# texte qui n’est pas en UTF-8, migration) : lecture seule, quitte avec le code de sortie 1 s’il trouve quelque chose
pipenv run ./dev.py db check --integrity

# Lister les codes de devise qui ne sont pas des codes ISO : ne change rien, quitte avec le code de sortie 1 s’il y en a
pipenv run ./dev.py db currencies

# Mettre à niveau et vérifier un autre fichier de base de données, par exemple une copie
pipenv run ./dev.py db upgrade /path/to/copy/app.db
pipenv run ./dev.py db check /path/to/copy/app.db
```

`db upgrade` amène la base de données à la dernière migration ; `db current` affiche celle où elle se trouve.

- 📄 Sans chemin, les commandes utilisent la base de données configurée. Un chemin désigne un autre fichier SQLite : un chemin relatif part de la racine du projet, quel que soit le dossier depuis lequel vous exécutez la commande. Le fichier doit exister, sauf pour `db upgrade`, qui le crée (dossier compris) et le met à jour.
- 🐳 **Dans Docker**, le chemin se trouve à l’intérieur du conteneur : `LibreFolio-data/` correspond à `/app/backend/data/prod-docker`, la base de données est `sqlite/app.db` dans ce dossier. `db current`, `db check` et `db currencies` : serveur en cours d’exécution, `docker compose exec librefolio python dev.py db current <path>`. `db upgrade` et `db downgrade` : serveur arrêté (`docker compose stop librefolio`), puis un conteneur ponctuel, `docker compose run --rm librefolio python dev.py db upgrade <path>` ([détails](docker_advanced.md#docker-exec)).

### 🔤 Deux comptes avec la même adresse e-mail {: #email-case-conflict }

Une adresse e-mail n’appartient qu’à un seul compte, quelles que soient les majuscules. Si la base de données d’une version antérieure contient deux comptes dont les adresses ne diffèrent que par les majuscules (`Anna@example.com` et `anna@example.com`), la mise à niveau s’arrête à la migration qui vérifie ce point et le serveur ne démarre pas. Les migrations précédentes restent appliquées, aucun compte n’est modifié, le démarrage suivant reprend à partir de là. Le journal (ou la sortie de `db upgrade`) nomme les comptes par id et nom d’utilisateur, jamais par adresse ; un `;` sépare un groupe du suivant :

```text
Email addresses must be unique regardless of case (release 1.3), and these accounts share one apart from upper and lower case: #3 'anna', #8 'anna_work'. Give all but one account of each group another address with …
```

LibreFolio ne fusionne jamais deux comptes : donnez une autre adresse à tous les comptes de chaque groupe sauf un, puis redémarrez LibreFolio.

=== "Sur l’hôte"

    Dans le terminal du serveur, dossier LibreFolio :

    ```bash
    pipenv run ./dev.py user set-email <username> <new_email>
    ```

=== "Docker"

    Dans le dossier de `docker-compose.yml`. Le serveur est le processus principal du conteneur, donc le conteneur ne reste pas actif et `docker compose exec` est inutile : utilisez un conteneur ponctuel.

    ```bash
    docker compose stop librefolio
    docker compose run --rm librefolio python dev.py user set-email <username> <new_email>
    docker compose start librefolio
    ```

### 🩹 Corrections post-migration {: #post-migration-fixes }

Juste après les migrations, chaque démarrage exécute les **corrections post-migration** : des réparations qu’une migration ne peut pas effectuer. Habituellement, il n’y a rien à faire. Dans le journal (la sortie du serveur, également enregistrée dans `logs/`), vous pouvez lire :

| Ligne de journal | Signification |
| --- | --- |
| ✅ `Post-migration fixes applied and verified` | Une réparation a été effectuée. Sur une grande base de données, ce démarrage est plus lent, une fois. |
| ⚠️ `Post-migration fix failed` | Base de données laissée en l’état, serveur démarré normalement. L’avertissement donne l’erreur et la copie de la base de données conservée à côté de l’originale jusqu’à ce que vous la supprimiez (`app.db.pre-autoincrement-20261008T101500Z.bak`). La correction est retentée au démarrage suivant. |
| 🩺 `Post-migration fixes skipped` | La copie n’a pas pu être effectuée, ou la base de données échoue au contrôle d’intégrité de SQLite. Rien n’a changé. |
| 🔗 `Foreign key violations already in the database, left as they are` | La base de données contient des références à des lignes qui n’existent plus, listées dans l’avertissement. Les corrections les laissent en l’état et s’exécutent quand même : une correction échoue uniquement sur une référence rompue qu’elle ajouterait elle-même. |

Le fichier vide `app.db.post-migration.lock`, à côté de la base de données, fait que les exécutions se relaient lorsque plusieurs workers démarrent ensemble : laissez-le en place.

Les corrections :

- **`autoincrement`** : lorsqu’un utilisateur, un courtier, un actif, une transaction, une route de conversion FX ou un événement d’actif est supprimé, son id n’est plus jamais réattribué. Pendant la conversion, la correction supprime les dossiers de rapports des courtiers qui n’existent plus, afin qu’un nouveau courtier n’en hérite pas.
- **`orphan_pair_halves`**, une fois : répare les transferts qu’une suppression de courtier a laissés sans leur autre moitié sur les courtiers restants.
    - 📈 Titres reçus du courtier supprimé → position d’ouverture au coût du transfert, à partir de la date du transfert. Le capital de ce courtier les compte à ce coût, et non à leur valeur de marché à l’arrivée, de sorte que son gain inclut aussi ce qu’ils ont gagné avant le transfert. Sans coût enregistré, ils restent sans coût et l’application signale une acquisition sans valeur d’achat : saisissez le coût dans la transaction.
    - 💶 Virements avec le courtier supprimé → dépôts ou retraits : le capital et le gain ne changent pas.
    - 📤 Titres envoyés **au** courtier supprimé : juste après les corrections, lors du même démarrage, chaque transfert devient un ajustement qui retire les titres du courtier émetteur, sans valeur : seule la quantité diminue, et le coût est comptabilisé comme une perte réalisée sur ce courtier. Une ligne de journal par transfert (`Lone transfer leg converted to an ADJUSTMENT-out without a value`). Si la base de données échoue au contrôle rapide de SQLite, ces transferts restent en l’état (`Lone transfer legs left as they are: the database failed its quick check`). Si l’étape entière échoue (`Lone transfer legs could not be converted; starting normally`), rien n’est modifié et le serveur démarre quand même.
- **`event_types`**, une fois : répare les événements d’actif dont le type n’est pas connu de LibreFolio, comme `dividend` ou `dividendo` saisis à la main dans un CSV. Jusqu’à présent, un tel événement faisait échouer le chargement de toute la liste des événements de l’actif, si bien qu’aucun n’était affiché.
    - ✅ Un type qui ne diffère que par la casse ou les espaces (`dividend`, ` Split `) est corrigé.
    - 🗑️ Un événement dont le type reste inconnu est supprimé. Une transaction liée est conservée, sans son événement : reliez-la à nouveau au bon événement si nécessaire.

??? tip "⌨️ Exécuter les corrections à la main — pour les prévisualiser ou réessayer une correction échouée"

    **Sur l’hôte**, dans le terminal du serveur, dossier LibreFolio, **avec le serveur arrêté** (le script ne le vérifie pas). Dans Docker : [Corrections post-migration avec le serveur arrêté](docker_advanced.md#post-migration-fixes).

    ```bash
    # Prévisualisation : signaler ce qui serait corrigé, ne rien changer
    pipenv run python -m backend.app.db.post_migration --dry-run

    # Appliquer les corrections
    pipenv run python -m backend.app.db.post_migration
    ```

    Le script affiche chaque correction comme `clean` (rien à faire), `would_apply` (exécution à blanc), `applied` ou `failed`, avec les dossiers de courtiers orphelins, une copie conservée et toute erreur, puis une ligne pour chaque transfert de titres envoyé à un courtier supprimé (`Lone transfer leg …`) ; il quitte avec le code de sortie `1` lorsqu’une opération a échoué. `--db PATH` et `--data-dir PATH` le pointent vers une autre base de données ou un autre répertoire de données.

    Pour voir ce que `orphan_pair_halves` fera sur votre base de données, exécutez `--dry-run` avant le premier démarrage de la nouvelle version : il affiche `Fix orphan_pair_halves: would_apply` lorsqu’il y a quelque chose à réparer, et un avertissement liste les transactions par id, regroupées par conversion (`TRANSFER->ADJUSTMENT`), avec celles qui resteront sans coût et les transferts de titres envoyés à un courtier supprimé ; ces transferts reçoivent une ligne chacun après les corrections (`would become an ADJUSTMENT-out without a value`). Le script affiche sur la console ce que le serveur écrirait dans le journal : l’avertissement et, lors d’une exécution réelle, une ligne par transaction modifiée (avec `LOG_LEVEL` à `INFO`, la valeur par défaut). Il n’écrit aucun fichier de journal : conservez sa sortie si vous voulez garder une trace de la réparation.

🔗 Fonctionnement interne des corrections : [Schéma de la base de données — Corrections post-migration](../developer/architecture/database/post_migration.md#post-migration-fixes).

### 💱 Codes de devise qui ne sont pas des codes ISO {: #currency-codes }

LibreFolio n’enregistre une devise que sous forme de code alphabétique ISO 4217 (`EUR`, `USD`). Une base de données d’une version antérieure peut aussi contenir un nom ou un code numérique, enregistré tel qu’écrit : `Euro`, `978`. Une telle valeur est toujours lisible, mais une modification qui enregistre à nouveau sa ligne est refusée tant que le code n’est pas corrigé, et ses montants ne sont pas additionnés à ceux du code ISO : `978` et `EUR` forment deux soldes. Une sauvegarde restaurée peut réintroduire de telles valeurs.

Peu après chaque démarrage, le journal avertit lorsque la base de données en contient ; LibreFolio ne les modifie pas de lui-même :

```text
Stored currency codes that are not ISO 4217 codes: an edit of their rows is refused until they are corrected (./dev.py db currencies lists them)
```

**Sur l’hôte** ou **dans Docker avec le serveur en cours d’exécution** (`docker compose exec librefolio python dev.py db currencies`) :

```bash
# Où chaque valeur est stockée, combien de lignes la contiennent et le code ISO qu’elle représente
pipenv run ./dev.py db currencies

# Un autre fichier de base de données, par exemple une copie
pipenv run ./dev.py db currencies /path/to/copy/app.db
```

La commande liste les valeurs sans rien modifier.

- 🔎 Chaque ligne nomme l’emplacement (`transactions.currency`, `assets.currency`, les étapes d’une route FX, les paramètres d’un fournisseur, la devise de base d’un utilisateur…), la valeur, le nombre de lignes qui la contiennent et le code ISO qu’elle représente : `978` correspond à `EUR`, `US DOLLAR` à `USD`.
- ➖ Un tiret : aucun code unique. Un nom partagé par deux devises (`Bolívar Soberano` : `VED` ou `VES`), une valeur qui n’est pas une devise, ou un code qui compte des centimes plutôt que des unités (`GBX`, `ZAC`, `ILA`), à ne jamais renommer simplement.
- 🔤 Un code en minuscules ou avec des espaces (`eur`) est aussi listé : la bonne devise, sous une forme que les comparaisons exactes ne repèrent pas.
- 🧱 Une valeur enregistrée sous forme d’octets bruts ou de texte qui n’est pas de l’UTF-8 valide, ce que seule une base endommagée ou fabriquée à la main contient, apparaît dans la notation SQLite (`X'455552'`) avec un tiret : ce n’est jamais un code.
- 🚦 Code de sortie `0` lorsque tous les codes sont ISO, `1` lorsqu’elle en liste certains, `2` lorsqu’elle ne peut pas lire la base de données.

### 🔧 Ajouter les paramètres globaux manquants

**Sur l’hôte** ou **dans Docker avec le serveur en cours d’exécution** :

```bash
pipenv run ./dev.py user init-settings
```

Ajoute les [paramètres globaux](settings.md) manquants avec leurs valeurs par défaut, comme le fait chaque démarrage, mais sans démarrer le serveur ; la commande ne modifie jamais une valeur déjà définie.

### 🧹 Réinitialiser la base de données

**Sur l’hôte**, dans le terminal du serveur, dossier LibreFolio, **avec le serveur arrêté** :

```bash
pipenv run ./dev.py db create-clean
```

!!! warning "Toutes les données seront perdues"

    `db create-clean` supprime la base de données et en crée une vide. Comme `db upgrade`, elle refuse de s’exécuter tant que le serveur est démarré. Les fichiers téléversés et les rapports de courtiers restent sur le disque : [Initialisation et réinitialisation de la base de données](host_installation.md#database-reset).

---

## 📋 Arborescence complète des commandes

```bash
# Toutes les commandes, par catégorie
pipenv run ./dev.py --help

# Les options d’une commande
pipenv run ./dev.py server --help
```

??? info "👩‍💻 Commandes pour les développeurs et la documentation"

    - **Frontend** : `pipenv run ./dev.py front build`, `front dev`, `front check` — [Développement du frontend](../developer/frontend/index.md)
    - **Tests** : `pipenv run ./dev.py test all` — [Parcours de test](../developer/test-walkthrough/index.md)
    - **Client API** : `pipenv run ./dev.py api sync` — [Vue d’ensemble de l’API](../developer/api/overview.md)
    - **i18n** : `pipenv run ./dev.py i18n audit` — [Internationalisation](../developer/frontend/i18n/index.md)
    - **Documentation** : `pipenv run ./dev.py mkdocs deploy` publie cette documentation sur GitHub Pages ; `pipenv run ./dev.py mkdocs gallery` régénère les captures d’écran avec Playwright sur un serveur de test (`--no-populate` conserve les données de test actuelles).

    La boîte à outils complète du développeur : [Guide du flux de travail du développeur](../developer/dev_workflow.md).

---

## 🔗 Voir aussi

- 📄 **[Outils d’administration en ligne de commande : sauvegardes](cli_backup/index.md)** — Sauvegarder l’instance
