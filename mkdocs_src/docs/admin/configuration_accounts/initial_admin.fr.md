# 👑 L’administrateur initial {: #initial-admin }

LibreFolio peut créer lui-même l’administrateur d’une nouvelle instance, à son premier démarrage, pour l’adresse que vous lui indiquez : personne ne peut s’inscrire en premier et prendre sa place.

Cette fonction est destinée aux installations réalisées avec un script ou Docker Compose. Sans ces variables, rien ne change, et le premier compte inscrit devient l’administrateur ([Qui peut s’inscrire](../settings/registration.md)).

## 🔧 Les variables {: #variables }

### `LIBREFOLIO_ADMIN_EMAIL` {: #librefolio-admin-email }

L’adresse e-mail de l’administrateur. La définir active l’administrateur initial.

**Valeur par défaut** : non définie.

### `LIBREFOLIO_ADMIN_USERNAME` {: #librefolio-admin-username }

Le nom d’utilisateur de l’administrateur : de 3 à 50 caractères, sans `@`, comme lors de l’inscription. Sur une instance gérée, c’est aussi le nom d’utilisateur d’[un compte créé pour le propriétaire](../cli_backup/pending.md#pending-new-owner) après une restauration.

**Valeur par défaut** : `admin`.

### `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` {: #librefolio-admin-bootstrap-token }

Facultatif : le jeton du lien d’initialisation, pour un script qui remet lui-même le lien. Voir [Secrets](../configuration_secrets/secrets.md#secrets).

**Valeur par défaut** : non définie : LibreFolio génère le jeton.

De 32 à 200 caractères, uniquement des lettres, des chiffres et `-` `.` `_` `~`, comme la sortie de `openssl rand -hex 32`. `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` le lit plutôt dans un fichier.

Une valeur vide équivaut à une variable non définie. Les espaces autour de l’adresse e-mail et du nom d’utilisateur n’ont pas d’importance ; le jeton est utilisé exactement tel qu’il est écrit, donc un espace qu’il contient, même à la fin, le rend inutilisable.

## ▶️ Mise en place {: #set-up }

**Où** : dans le fichier `.env` de LibreFolio, avant le premier démarrage de l’instance.

1. Définissez l’adresse de l’administrateur ; le nom d’utilisateur et le jeton uniquement si vous ne voulez pas ceux générés :

    ```env
    LIBREFOLIO_ADMIN_EMAIL=admin@example.com
    # LIBREFOLIO_ADMIN_USERNAME=admin
    # LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN=
    ```

2. Démarrez LibreFolio. Au premier démarrage d’une instance **sans aucun compte**, LibreFolio :

    1. crée l’administrateur, pas encore actif, avec un mot de passe aléatoire que personne ne connaît : personne ne peut encore se connecter avec celui-ci ;
    2. définit le [paramètre global](../settings/registration.md) **Inscription** sur **Sur invitation** ; `LIBREFOLIO_REGISTRATION`, lorsqu’elle est définie, décide toujours ;
    3. émet un **lien d’initialisation**, `/setup#token=…`, utilisable une seule fois, pendant 72 heures.

3. Remettez le lien à l’administrateur. Qui le remet dépend du jeton :

    ```mermaid
    flowchart LR
        T{Jeton défini<br>dans .env ?} -- oui --> S[Votre script<br>remet le lien]
        T -- non --> L[LibreFolio l'écrit<br>une fois dans son journal]
        L --> M{L'e-mail fonctionne ?}
        M -- oui --> E[...et l'envoie par e-mail à<br>LIBREFOLIO_ADMIN_EMAIL]
    ```

    Un jeton que vous choisissez reste le vôtre : LibreFolio ne le journalise pas et ne l’envoie pas par e-mail, donc seul votre script connaît le lien.

    - **Avec `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`** : le lien est l’adresse de l’instance suivie de `/setup#token=` et du jeton.
    - **Sans elle**, le journal contient l’avertissement `Setup link of the initial administrator, single use: open it to choose the password`, avec le lien dans `link` (avec Docker : `docker compose logs librefolio`).

        Le lien est l’adresse complète lorsque `LIBREFOLIO_PUBLIC_URL` est définie ; sinon, c’est le chemin, et `note` vous demande de placer l’adresse de votre serveur devant celui-ci.

    - **L’e-mail fonctionne** lorsqu’un serveur SMTP est configuré ([E-mail](../email/index.md)) et que `LIBREFOLIO_PUBLIC_URL` est définie. L’e-mail est dans la langue par défaut de l’instance et est envoyé une fois le serveur démarré, afin qu’un serveur de messagerie lent ne retarde jamais le démarrage.

        S’il ne peut pas être envoyé, le journal contient `Setup link of the initial administrator not emailed`, avec la raison, et le lien présent dans le journal fonctionne toujours.

4. L’administrateur ouvre le lien : la page d’initialisation de l’instance, où il choisit le mot de passe et se connecte. À partir de là, les variables ne créent plus rien : chaque démarrage journalise `LIBREFOLIO_ADMIN_* ignored: this instance already has accounts`, comme sur une instance qui possède déjà des comptes et aucun administrateur en attente.

**Pendant que l’administrateur attend** : personne ne peut s’inscrire comme premier compte, et l’administrateur occupe une place de `LIBREFOLIO_MAX_USERS`. Un redémarrage n’émet rien de nouveau et n’écrit plus le lien dans le journal.

**Avec `LIBREFOLIO_PASSWORD_LOGIN=off`**, l’administrateur associe le compte au fournisseur de connexion avant la fin de la première session ([pourquoi](password_login.md#with-initial-admin)).

**Lorsqu’aucun lien ne fonctionne plus**, chaque démarrage journalise un avertissement :

| Avertissement dans le journal | Quand |
| --- | --- |
| `The initial administrator's setup link has expired: run ./dev.py user setup-link…` | Le lien a expiré |
| `The initial administrator's setup link was withdrawn (cancelled, or its address changed): run ./dev.py user setup-link…` | Le lien a été [annulé](../users/waiting.md#cancel-setup) ou l’adresse de l’administrateur a changé |

Cette commande affiche un nouveau lien ([Un nouveau lien d’initialisation](../users/command_line/setup_link.md#setup-link)). Une nouvelle valeur de `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` donne aussi un nouveau lien, au démarrage suivant.

**Valeur inutilisable** : **empêche le serveur de démarrer**, sur toute instance, y compris une instance qui possède déjà des comptes :

- `LIBREFOLIO_ADMIN_USERNAME` ou `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` définie sans `LIBREFOLIO_ADMIN_EMAIL` ;
- une adresse e-mail invalide ;
- un nom d’utilisateur de moins de 3 ou de plus de 50 caractères, ou contenant un `@` : la connexion interprète un nom contenant `@` comme une adresse e-mail, et l’administrateur se connecte de toute façon avec l’adresse de `LIBREFOLIO_ADMIN_EMAIL` ;
- un jeton de moins de 32 ou de plus de 200 caractères, ou contenant un caractère autre que des lettres, des chiffres et `-` `.` `_` `~`, un espace compris ;
- un `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` qui ne peut pas fournir le jeton ([Secrets dans des fichiers](../configuration_secrets/secrets.md#secret-files)).

L’erreur se trouve dans la sortie de la console du serveur (`docker compose logs librefolio` avec Docker) : elle nomme la variable, jamais le jeton. Corrigez la valeur, puis redémarrez.
