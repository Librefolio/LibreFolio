# 👥 Configuration : comptes et recherche d’actifs

Qui peut **s’inscrire** à votre LibreFolio, combien de comptes il peut contenir, la limite sur les connexions échouées et l’**administrateur initial** ; puis deux options de la recherche d’actifs : l’ordre des fournisseurs de cours dans les résultats et la recherche web facultative.

- **Où l’écrire** : dans le fichier `.env` de LibreFolio ([Configuration](configuration/index.md), la première page du guide, explique le fichier et ses autres options). Redémarrez ensuite LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.
- **Depuis l’application** : les choix correspondants se trouvent dans les [Paramètres globaux](settings/index.md) (**Paramètres › Administration**). Une variable définie l’emporte : chaque ligne ci-dessous indique comment.

---

## 👥 Comptes et inscriptions {: #accounts }

**Où** : dans le fichier `.env` de LibreFolio, section **Accounts** de `.env.example` : décommentez une ligne pour la définir. Toutes sont facultatives ; une valeur vide équivaut à une variable non définie. Sans elles, ce sont les [Paramètres globaux](settings/index.md) qui décident ; trois autres variables, pour les installations réalisées avec un script et Docker Compose, créent l’[administrateur initial](#initial-admin) d’une nouvelle instance.

| Variable | Valeur par défaut | Ce qu’elle fait |
| --- | --- | --- |
| `LIBREFOLIO_REGISTRATION` | _non définie_ | Qui peut créer un compte : `open` (tout le monde), `invite` (uniquement avec un lien d’invitation) ou `disabled` (personne). Non définie : le paramètre **Inscription** décide. |
| `LIBREFOLIO_MAX_USERS` | _non définie_ (aucune limite) | Le nombre maximal de comptes que l’instance peut contenir : un nombre entier, au moins `1` ; toute autre valeur (`0`, `abc`, `-3`, `1.5`) empêche le serveur de démarrer. Voir [Quand l’instance est pleine](#user-limit). |
| `LIBREFOLIO_DEFAULT_LANGUAGE` | _non définie_ | La langue des comptes qui n’en ont pas choisi, et des e-mails destinés aux personnes qui n’ont pas encore de compte : `en`, `it`, `fr` ou `es`. Non définie : le paramètre **Langue par défaut** décide ; sur une nouvelle instance, l’anglais. |
| `LIBREFOLIO_DEFAULT_CURRENCY` | _non définie_ | La devise avec laquelle les nouveaux comptes démarrent : un code ISO 4217 que LibreFolio connaît, tel que `EUR`, `USD` ou `CHF`. Non définie : le paramètre **Devise par défaut** décide ; sur une nouvelle instance, `EUR`. |
| `LIBREFOLIO_DEFAULT_TIMEZONE` | _non définie_ | Le fuseau horaire de l’application, celui dans lequel sont lues les heures du [planificateur de données de marché](settings/scheduler.md#market-data-scheduler) : un nom IANA tel que `Europe/Rome` ou `America/New_York`. Non définie : le paramètre **Fuseau horaire** décide ; sur une nouvelle instance, `UTC`. |
| `LIBREFOLIO_PUBLIC_URL` | _non définie_ | L’adresse à laquelle vos utilisateurs ouvrent LibreFolio, avec `http://` ou `https://`, par exemple `https://librefolio.example.com` : le préfixe des liens d’invitation et de réinitialisation du mot de passe, et des liens contenus dans les e-mails. |
| `LIBREFOLIO_LOGIN_LIMIT` | `on` | La limitation des connexions échouées : `on` ou `off`, quelle que soit la casse, espaces autour de la valeur compris. `off` uniquement pour une instance de test. Toute autre valeur, `true`, `1` et `yes` compris, empêche le serveur de démarrer. Voir [Connexions échouées](#login-limit). |

- **`LIBREFOLIO_REGISTRATION`** — dans l’application : **Inscription**, dans les Paramètres globaux. Non définie : sur une nouvelle instance, le mode est **Sur invitation**, sauf si un administrateur l’a modifié. Définie : cette valeur l’emporte, et le paramètre global ne peut pas être modifié depuis l’application. La casse et les espaces autour de la valeur n’ont pas d’importance. Quelle que soit la valeur, le premier compte d’une nouvelle instance peut être créé depuis la page de connexion, avec **S’inscrire ici**, et devient l’administrateur ([Qui peut s’inscrire](settings/index.md)) ; avec `LIBREFOLIO_ADMIN_EMAIL`, LibreFolio crée directement cet administrateur à la place ([L’administrateur initial](#initial-admin)). `open` affiche également aux administrateurs qui ouvrent l’application depuis une adresse hors du réseau local un avertissement qui nomme cette variable ([L’avertissement lié à l’inscription ouverte](settings/index.md)).
- **`LIBREFOLIO_MAX_USERS`** — les comptes actifs comptent, tout comme chaque invitation jusqu’à son utilisation, sa révocation ou son expiration, chaque compte en attente de la vérification de son e-mail tant que son lien est valide, et l’[administrateur initial](#initial-admin) tant qu’il attend son initialisation ; les comptes désactivés ne comptent pas.
- **`LIBREFOLIO_DEFAULT_LANGUAGE`, `LIBREFOLIO_DEFAULT_CURRENCY`, `LIBREFOLIO_DEFAULT_TIMEZONE`** — dans l’application : **Langue par défaut** et **Devise par défaut** des [Paramètres globaux](settings/index.md), **Fuseau horaire** de la configuration du planificateur. La variable s’applique jusqu’à ce qu’un administrateur enregistre ce paramètre pour la première fois ; à partir de ce premier enregistrement, la valeur de l’administrateur l’emporte, même si elle revient à la valeur par défaut (anglais, `EUR`, `UTC`). La langue et la devise, quelle que soit la casse. Le serveur lui-même fonctionne toujours en UTC.
- **`LIBREFOLIO_PUBLIC_URL`** — qui l’utilise :
    - l’onglet [Utilisateurs](users/index.md) de Paramètres › Administration : les boîtes de dialogue d’invitation et de réinitialisation du mot de passe préremplissent leur champ **Adresse du serveur** avec cette valeur ; sans elle, avec l’adresse utilisée par le navigateur de l’administrateur. L’administrateur peut la modifier, et le navigateur vérifie ensuite que ce LibreFolio répond à cette adresse ;
    - la [ligne de commande](users/command_line.md) : elle la place devant les liens d’invitation et de réinitialisation du mot de passe qu’elle affiche ; sans elle, elle n’affiche que le chemin (`/invite#token=…`) et vous ajoutez l’adresse vous-même ;
    - les e-mails contenant un lien, sans fallback sur l’adresse du navigateur : sans elle, aucun e-mail d’invitation, aucun e-mail contenant le lien de réinitialisation du mot de passe et aucun e-mail de mot de passe oublié ([E-mail](email.md)).

    Une adresse qui contient un nom d’utilisateur ou un mot de passe est refusée : LibreFolio fonctionne comme si elle n’était pas définie.

**Valeur incorrecte**, deux comportements :

- **`LIBREFOLIO_REGISTRATION` et `LIBREFOLIO_PUBLIC_URL` n’empêchent pas le serveur de démarrer**, contrairement aux [options principales](configuration/index.md) : LibreFolio reste du côté sûr et écrit une erreur dans le journal la première fois que chaque processus serveur a besoin de la valeur : `Invalid account configuration`, avec la variable et sa valeur dans `problem` (une adresse qui contient un `@` n’est pas affichée : elle peut porter un nom d’utilisateur ou un mot de passe) et, dans `consequence`, ce que cela coûte tant que vous ne corrigez pas :

    | Valeur incorrecte | Ce que fait LibreFolio | `consequence` dans le journal |
    | --- | --- | --- |
    | `LIBREFOLIO_REGISTRATION` autre qu’un des trois modes | L’inscription est fermée et le paramètre global reste verrouillé | `registration stays closed until it is fixed` |
    | `LIBREFOLIO_PUBLIC_URL` sans `http://` ou `https://`, ou avec un nom d’utilisateur ou un mot de passe | Ignorée, comme si elle n’était pas définie : la [ligne de commande](users/command_line.md) n’affiche que le chemin et indique pourquoi sous chaque lien ; les boîtes de dialogue de l’onglet [Utilisateurs](users/index.md) partent de l’adresse du navigateur ; aucun e-mail contenant un lien et, lorsque l’e-mail fonctionne, le journal de démarrage contient aussi un [avertissement](configuration_security/startup_checks.md#startup-checks) ([E-mail](email.md)) | `links show the bare path until it is fixed` |

- **Les cinq autres empêchent le serveur de démarrer** avec une valeur autre que celles autorisées dans le tableau ci-dessus (comme le fait une valeur inutilisable de l’[administrateur initial](#initial-admin)). L’erreur se trouve dans la sortie de la console du serveur (`docker compose logs librefolio` avec Docker) et nomme la variable et la valeur : `LIBREFOLIO_LOGIN_LIMIT='yes': expected on or off`, `LIBREFOLIO_MAX_USERS='abc': expected a whole number of at least 1`.

Corrigez la valeur, puis redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

### 📏 Quand l’instance est pleine {: #user-limit }

Lorsque les comptes actifs, les invitations en attente, les comptes en attente de la vérification de leur e-mail et un [administrateur initial](#initial-admin) en attente de son initialisation atteignent `LIBREFOLIO_MAX_USERS` :

- personne ne peut s’inscrire sans invitation, quel que soit le mode d’[Inscription](settings/index.md) ;
- un lien d’invitation déjà envoyé fonctionne toujours : sa place a été comptée lors de sa création ;
- les administrateurs ne peuvent pas créer d’invitations ni réactiver de comptes, sauf depuis la [ligne de commande](users/command_line.md) : `user create`, `user invite` et `user activate` affichent un avertissement, puis continuent. `user activate` n’en affiche aucun pour un compte qui occupe déjà sa place : un compte en attente de la vérification de son e-mail tant que son lien est valide, ou l’administrateur initial en attente de son initialisation.

Une place se libère lorsqu’un compte est désactivé ou supprimé, lorsqu’une invitation est révoquée ou expire, ou lorsque le lien d’un compte en attente de la vérification de son e-mail expire (voir *Vérification de l’e-mail* dans [E-mail](email.md)). Le premier compte d’une nouvelle instance peut toujours être créé.

### 📉 Quand la limite diminue {: #user-limit-over }

Si les comptes **actifs** sont plus nombreux que `LIBREFOLIO_MAX_USERS` — vous avez abaissé la limite et redémarré, ou vous avez restauré une sauvegarde contenant plus d’utilisateurs que la limite ne l’autorise — l’instance est *au-dessus de la limite*. LibreFolio ne supprime personne : il demande à un administrateur de choisir.

- **Qui est concerné** : uniquement `active > limit`. Avec exactement autant de comptes actifs que la limite, rien ne se passe. Les invitations et les comptes en attente de leur vérification occupent des places mais ne déclenchent jamais cet état.
- **Ce que voient tous les autres** jusqu’à ce que le choix soit fait : un message indiquant qu’un administrateur doit choisir qui conserve l’accès. Personne d’autre qu’un administrateur ne peut entrer, et les administrateurs ne voient rien d’autre que ce choix.
- **Une limite que LibreFolio ne peut pas lire** (`LIBREFOLIO_MAX_USERS=abc`, `0`) ne déclenche jamais cet état : le serveur ne démarre pas tant que vous n’avez pas corrigé la valeur, donc une faute de frappe ne peut pas bloquer tout le monde.

**Où** : dans l’application, en tant qu’administrateur.

1. Connectez-vous. Avant toute autre page, la liste des comptes actifs s’affiche : votre compte est coché et ne peut pas être décoché ; chaque ligne indique combien de courtiers le compte possède **seul** (ces courtiers restent, mais personne d’autre ne peut y accéder tant que le compte n’est pas réactivé) ; un compteur indique combien de comptes sont choisis par rapport au nombre autorisé par la limite.
2. Avant tout, effectuez la sauvegarde complète : la même page la propose, afin que les données puissent être emportées avant que quiconque soit désactivé.
3. Choisissez qui conserve l’accès, puis **Désactiver les autres et continuer**. La page indique combien d’invitations seront annulées avant que vous confirmiez.

   Résultat : les comptes non choisis sont **désactivés**, pas supprimés : ils sont déconnectés, ne peuvent plus se connecter et conservent toutes leurs données ; vous pouvez en réactiver un lorsqu’une place se libère ([Quand l’instance est pleine](#user-limit)). Les invitations en attente sont annulées, des plus récentes aux plus anciennes, seulement dans la mesure où les comptes choisis ont besoin de leurs places.

Aucune étape spéciale n’est nécessaire après une restauration : les comptes restaurés sont comptés de la même manière.

### 🚦 Connexions échouées {: #login-limit }

Lorsque les connexions continuent d’échouer, LibreFolio cesse de vérifier les mots de passe pendant un moment : personne ne peut essayer mot de passe après mot de passe jusqu’à ce qu’un fonctionne. La limitation est active, sauf si vous la désactivez.

| Limite | Au-delà |
| --- | --- |
| 10 connexions échouées toutes les 15 minutes avec le même nom d’utilisateur ou la même adresse e-mail, qu’un compte les possède ou non | Toute connexion avec ce nom d’utilisateur ou cette adresse e-mail est refusée, le mot de passe correct compris, jusqu’à ce que l’échec le plus ancien date de 15 minutes. |
| 50 connexions échouées toutes les 15 minutes depuis la même adresse, quels que soient le nom d’utilisateur ou l’adresse e-mail utilisés ; une adresse IPv6 compte par son /64, le bloc qu’un abonné détient habituellement. Ne sont pas comptées les connexions qui passent par un proxy auquel LibreFolio ne fait pas confiance, sur une adresse locale : voir *Derrière un proxy inverse* ci-dessous | Toute connexion depuis cette adresse est refusée, pour n’importe quel compte, jusqu’à ce que l’échec le plus ancien date de 15 minutes. |

**Ce que voit l’utilisateur** : la page de connexion affiche *Trop de tentatives de connexion : attendez quelques minutes et réessayez.* L’attente est de 15 minutes au maximum. La réponse est la même, que le compte existe ou non : la limitation ne révèle pas quels comptes existent.

**Ce qui compte comme un échec** :

- un mot de passe incorrect, ou un nom d’utilisateur ou une adresse e-mail qu’aucun compte ne possède ;
- **un mot de passe actuel incorrect** dans **Changer le mot de passe**, ou lorsqu’un utilisateur modifie sa propre adresse e-mail dans l’onglet Profil ([Profil](../user/settings/profile/index.md)) : cela compte comme une connexion échouée avec le nom d’utilisateur du compte, depuis la même adresse. Ainsi, 10 mots de passe actuels incorrects bloquent aussi la connexion avec ce nom d’utilisateur, et les connexions échouées avec le nom d’utilisateur bloquent ces deux vérifications : **Changer le mot de passe** et l’onglet Profil affichent alors *Trop de mots de passe incorrects : attendez quelques minutes et réessayez.* La suppression de son propre compte ne demande aucun mot de passe : rien à limiter ici ;
- **un mot de passe incorrect dans Renvoyer le lien** : sur la page de connexion, un compte en attente de la vérification de son e-mail dispose de **Renvoyer le lien**, qui vérifie le nom d’utilisateur ou l’adresse e-mail et le mot de passe comme le ferait une connexion ([Vérification de l’e-mail](email_flows/verification.md#verification)). Cela compte comme une connexion échouée avec ce qui a été saisi, depuis la même adresse ; au-delà de la limite, la demande est refusée avant même la vérification du mot de passe, et la page indique dans combien de minutes réessayer. Le bon mot de passe efface les échecs liés à ce qui a été saisi, comme le fait une connexion réussie. Ses propres limites s’appliquent toujours ([Limites des e-mails de vérification](email_flows/verification_limits.md#verification-limits)).

**Ce qui ne compte pas** :

- le bon mot de passe d’un compte désactivé, ou d’un compte encore en attente de la vérification de son e-mail : ni un échec ni une réussite ;
- une connexion que la limitation refuse : elle n’est pas comptée et son mot de passe n’est même pas vérifié, donc réessayer ne prolonge pas l’attente ;
- les liens d’invitation et de réinitialisation du mot de passe : leurs jetons sont de longues valeurs aléatoires que personne ne peut deviner, et une limite par adresse pourrait les refuser à tous les utilisateurs derrière le même routeur. **Mot de passe oublié ?** ne demande aucun mot de passe et possède ses propres limites : voir [Mots de passe oubliés](email_flows/forgot_password.md#forgot-password).

**Comment elles sont comptées** :

- **une connexion réussie** efface les échecs associés au nom d’utilisateur ou à l’adresse e-mail utilisés, pas ceux de l’adresse d’où elle provient ;
- **le nom d’utilisateur et l’adresse e-mail sont comptés séparément**, même pour un seul compte : une personne qui devine son mot de passe obtient 10 essais avec le nom d’utilisateur et 10 avec l’adresse e-mail toutes les 15 minutes, tout en restant dans la limite de 50 de sa propre adresse. La casse des lettres A à Z n’a pas d’importance : `Alice` et `alice` partagent un même compteur ;
- **conservées en mémoire**, par chaque processus serveur : un redémarrage oublie tous les compteurs, ce qui permet aussi à un utilisateur qui ne peut pas attendre de se reconnecter immédiatement. Avec plusieurs processus serveur (`./dev.py server --workers N`), chacun conserve ses propres compteurs, de sorte que les limites sont N fois celles-ci ; l’image Docker n’en exécute qu’un seul.

**Derrière un proxy inverse**, l’adresse comptée est celle du visiteur, telle que LibreFolio la lit. Indiquez votre proxy à LibreFolio, en le listant dans `FORWARDED_ALLOW_IPS` ou en nommant l’en-tête qu’il définit dans `LIBREFOLIO_CLIENT_IP_HEADER` : où et comment, dans [L’adresse du visiteur](connection_proxy.md#client-address). D’ici là, LibreFolio voit chaque visiteur avec l’adresse du proxy, et ce qui se passe dépend de l’emplacement du proxy :

| Proxy auquel LibreFolio ne fait pas confiance | Ce qui se passe |
| --- | --- |
| Sur une **adresse locale** (un réseau Docker, votre propre réseau ou votre VPN), comme un conteneur proxy devant l’image Docker, la configuration habituelle | LibreFolio exclut de la limite par adresse les connexions qui passent par ce proxy, afin que 50 connexions échouées provenant de n’importe qui ne puissent pas refuser toutes les connexions. La limite par nom d’utilisateur ou adresse e-mail continue de les compter. Le journal contient un avertissement par processus serveur, la première fois qu’une requête passant par un tel proxy rencontre une limite par adresse : `Requests come through a reverse proxy that LibreFolio does not trust: the limits per client address skip them. List the proxy in FORWARDED_ALLOW_IPS, or name the header it sets in LIBREFOLIO_CLIENT_IP_HEADER` |
| Sur une **adresse publique**, comme un CDN | Chaque visiteur partage l’adresse du proxy et son compteur : 50 connexions échouées provenant de n’importe qui refusent toutes les connexions passant par le proxy, mots de passe corrects compris, pendant jusqu’à 15 minutes |

**La désactiver**, uniquement pour une instance de test dont les tests automatisés se connectent volontairement de manière incorrecte : n’importe qui peut alors essayer des mots de passe sans pause.

**Où** : dans le fichier `.env` de LibreFolio.

1. Ajoutez la ligne (la casse n’a pas d’importance) :

    ```env
    LIBREFOLIO_LOGIN_LIMIT=off
    ```

2. Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

    Plus rien n’est compté et plus rien n’est refusé. Chaque démarrage journalise un [avertissement](configuration_security/startup_checks.md#startup-checks), avec `accounts.login_limit` dans `check` : `LIBREFOLIO_LOGIN_LIMIT=off: failed sign-ins are not limited; turn it back on unless this is a test instance`. La même vérification, à la demande, se trouve dans l’onglet **Sécurité** de **Paramètres › Administration** : un avertissement, compté dans le nombre affiché sur l’onglet, jusqu’à ce que la limitation soit réactivée («Sécurité» dans les [Paramètres globaux](settings/index.md)).

3. Pour réactiver la limitation, supprimez la variable ou définissez-la à `on`, puis redémarrez : elle s’applique dès le démarrage suivant. Toute autre valeur empêche le serveur de démarrer ([Comptes et inscriptions](#accounts)).

### 👑 L’administrateur initial {: #initial-admin }

LibreFolio peut créer lui-même l’administrateur d’une nouvelle instance, à son premier démarrage, pour l’adresse que vous lui indiquez : personne ne peut s’inscrire en premier et prendre sa place. Cette fonction est destinée aux installations réalisées avec un script ou Docker Compose. Sans ces variables, rien ne change, et le premier compte inscrit devient l’administrateur ([Qui peut s’inscrire](settings/index.md)).

| Variable | Valeur par défaut | Ce qu’elle fait |
| --- | --- | --- |
| `LIBREFOLIO_ADMIN_EMAIL` | _non définie_ | L’adresse e-mail de l’administrateur. La définir active l’administrateur initial. |
| `LIBREFOLIO_ADMIN_USERNAME` | `admin` | Le nom d’utilisateur de l’administrateur : de 3 à 50 caractères, sans `@`, comme lors de l’inscription. |
| `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` | _non définie_ | Facultatif : le jeton du lien d’initialisation, pour un script qui remet lui-même le lien. De 32 à 200 caractères, uniquement des lettres, des chiffres et `-` `.` `_` `~`, puisqu’il circule dans un lien : par exemple la sortie de `openssl rand -hex 32`. `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` le lit plutôt dans un fichier : voir [Secrets](configuration_secrets/secrets.md#secrets). Non définie : LibreFolio génère le jeton. |

Une valeur vide équivaut à une variable non définie. Les espaces autour de l’adresse e-mail et du nom d’utilisateur n’ont pas d’importance ; le jeton est utilisé exactement tel qu’il est écrit, donc un espace qu’il contient, même à la fin, le rend inutilisable.

**Où** : dans le fichier `.env` de LibreFolio, avant le premier démarrage de l’instance.

1. Définissez l’adresse de l’administrateur ; le nom d’utilisateur et le jeton uniquement si vous ne voulez pas ceux générés :

    ```env
    LIBREFOLIO_ADMIN_EMAIL=admin@example.com
    # LIBREFOLIO_ADMIN_USERNAME=admin
    # LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN=
    ```

2. Démarrez LibreFolio. Au premier démarrage d’une instance **sans aucun compte**, LibreFolio :

    1. crée l’administrateur, pas encore actif, avec un mot de passe aléatoire que personne ne connaît : personne ne peut encore se connecter avec celui-ci ;
    2. définit le [paramètre global](settings/index.md) **Inscription** sur **Sur invitation** ; `LIBREFOLIO_REGISTRATION`, lorsqu’elle est définie, décide toujours ;
    3. émet un **lien d’initialisation**, `/setup#token=…`, utilisable une seule fois, pendant 72 heures.

3. Remettez le lien à l’administrateur. Qui le remet dépend du jeton :

    - **Avec `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`**, la personne qui l’a choisi : le lien est l’adresse de l’instance suivie de `/setup#token=` et du jeton. LibreFolio ne le journalise pas et ne l’envoie pas par e-mail.
    - **Sans elle**, LibreFolio génère le jeton et remet lui-même le lien :
        - il écrit le lien **une fois** dans son journal, sous forme d’avertissement : `Setup link of the initial administrator, single use: open it to choose the password`, avec le lien dans `link` (avec Docker : `docker compose logs librefolio`). Le lien est l’adresse complète lorsque `LIBREFOLIO_PUBLIC_URL` est définie ; sinon, c’est le chemin, et `note` vous demande de placer l’adresse de votre serveur devant celui-ci ;
        - il envoie le lien par e-mail à `LIBREFOLIO_ADMIN_EMAIL` lorsque l’e-mail fonctionne, c’est-à-dire avec un serveur SMTP configuré ([E-mail](email.md)) et `LIBREFOLIO_PUBLIC_URL` définie. L’e-mail est dans la langue par défaut de l’instance et est envoyé une fois le serveur démarré, afin qu’un serveur de messagerie lent ne retarde jamais le démarrage. S’il ne peut pas être envoyé, le journal contient `Setup link of the initial administrator not emailed`, avec la raison, et le lien présent dans le journal fonctionne toujours.

4. L’administrateur ouvre le lien : la page d’initialisation de l’instance, où il choisit le mot de passe et se connecte. À partir de là, les variables ne créent plus rien : chaque démarrage journalise `LIBREFOLIO_ADMIN_* ignored: this instance already has accounts`, comme sur une instance qui possède déjà des comptes et aucun administrateur en attente.

**Pendant que l’administrateur attend** : personne ne peut s’inscrire comme premier compte, et l’administrateur occupe une place de `LIBREFOLIO_MAX_USERS`. Un redémarrage n’émet rien de nouveau et n’écrit plus le lien dans le journal.

**Lorsqu’aucun lien ne fonctionne plus**, chaque démarrage journalise un avertissement :

| Avertissement dans le journal | Quand |
| --- | --- |
| `The initial administrator's setup link has expired: run ./dev.py user setup-link…` | Le lien a expiré |
| `The initial administrator's setup link was withdrawn (cancelled, or its address changed): run ./dev.py user setup-link…` | Le lien a été [annulé](users/waiting.md#cancel-setup) ou l’adresse de l’administrateur a changé |

Cette commande affiche un nouveau lien ([Un nouveau lien d’initialisation](users/command_line.md#setup-link)). Une nouvelle valeur de `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` donne aussi un nouveau lien, au démarrage suivant.

**Valeur inutilisable** : **empêche le serveur de démarrer**, sur toute instance, y compris une instance qui possède déjà des comptes :

- `LIBREFOLIO_ADMIN_USERNAME` ou `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` définie sans `LIBREFOLIO_ADMIN_EMAIL` ;
- une adresse e-mail invalide ;
- un nom d’utilisateur de moins de 3 ou de plus de 50 caractères, ou contenant un `@` : la connexion interprète un nom contenant `@` comme une adresse e-mail, et l’administrateur se connecte de toute façon avec l’adresse de `LIBREFOLIO_ADMIN_EMAIL` ;
- un jeton de moins de 32 ou de plus de 200 caractères, ou contenant un caractère autre que des lettres, des chiffres et `-` `.` `_` `~`, un espace compris ;
- un `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` qui ne peut pas fournir le jeton ([Secrets dans des fichiers](configuration_secrets/secrets.md#secret-files)).

L’erreur se trouve dans la sortie de la console du serveur (`docker compose logs librefolio` avec Docker) : elle nomme la variable, jamais le jeton. Corrigez la valeur, puis redémarrez.

---

## 🥇 L’ordre des fournisseurs de cours dans la recherche {: #provider-order }

Lorsque vous créez un actif, la recherche interroge tous les fournisseurs de cours en même temps et liste les résultats fournisseur par fournisseur. Chaque fournisseur déclare son niveau, **premium** (une source pour laquelle une instance se porte garante, comme des données sous licence) ou **communautaire** (par défaut), ainsi que sa priorité au sein de ce niveau. Les résultats des fournisseurs premium viennent en premier. Aucun des fournisseurs livrés avec LibreFolio n’est premium, donc, sans fournisseur premium, la recherche conserve son ordre.

**Où** : dans le fichier `.env` de LibreFolio. Redémarrez LibreFolio après une modification : le serveur reçoit les variables de `.env` à son démarrage et les applique à partir de la recherche suivante.

| Variable | Valeur par défaut | Ce qu’elle fait |
| --- | --- | --- |
| `LIBREFOLIO_ASSET_PROVIDERS_PREMIUM` | _non définie_ | Les fournisseurs à considérer comme premium, par code, séparés par des virgules, par exemple `yfinance,justetf` : exactement ceux-ci, quelles que soient leurs déclarations. Non définie : ce que chaque fournisseur déclare. |
| `LIBREFOLIO_ASSET_PROVIDERS_ORDER` | _non définie_ | Les fournisseurs à lister en premier, dans cet ordre, par code, séparés par des virgules ; les autres suivent dans leur ordre déclaré. Les fournisseurs premium viennent toujours avant les autres. Non définie : ce que chaque fournisseur déclare. |

- Les codes des fournisseurs livrés avec LibreFolio sont `yfinance`, `justetf`, `borsa_italiana`, `coingecko`, `css_scraper` et `scheduled_investment` ; un fournisseur que vous ajoutez possède le sien. La casse et les espaces autour des codes n’ont pas d’importance.
- Un code qu’aucun fournisseur ne possède est ignoré, et le serveur le journalise une fois.

---

## 🔌 Les fournisseurs actifs {: #enabled-providers }

Par défaut, tous les fournisseurs de cours, tous les fournisseurs de taux de change et tous les enrichisseurs (une source du profil de l’actif) livrés avec LibreFolio, ou qui lui sont ajoutés, sont actifs. Une instance peut n’en conserver que quelques-uns : les autres n’existent alors pas pour elle. Ils ne sont pas listés, pas interrogés, pas proposés lorsque vous affectez un fournisseur à un actif ou à une route de taux de change, et leurs paramètres ne sont pas affichés. Un fournisseur apporté par une mise à jour reste désactivé jusqu’à ce que vous le listiez.

**Où** : dans le fichier `.env` de LibreFolio. Redémarrez LibreFolio après une modification : le serveur reçoit les variables de `.env` à son démarrage.

| Variable | Valeur par défaut | Ce qu’elle fait |
| --- | --- | --- |
| `LIBREFOLIO_ASSET_PROVIDERS_ENABLED` | _non définie_ | Les fournisseurs de cours à conserver, par code, séparés par des virgules, par exemple `yfinance,justetf`. Non définie : tous. |
| `LIBREFOLIO_FX_PROVIDERS_ENABLED` | _non définie_ | Les fournisseurs de taux de change à conserver, par code, séparés par des virgules, par exemple `ecb,fed`. Non définie : tous. Les taux saisis manuellement (`MANUAL`) restent toujours. |
| `LIBREFOLIO_ENRICHERS_ENABLED` | _non définie_ | Les enrichisseurs à conserver, les sources du profil de l’actif, par code, séparés par des virgules, par exemple `justetf`. Non définie : tous. Un actif lié à un enrichisseur laissé de côté conserve sa liaison et son profil, et n’est plus alimenté par celui-ci. |

- La casse et les espaces autour des codes n’ont pas d’importance. Un code qu’aucun fournisseur ne possède est ignoré, et le serveur le journalise une fois. Une liste composée uniquement de tels codes ne laisse aucun fournisseur actif (sauf `MANUAL`) : vérifiez le journal après une modification.
- Rien n’est supprimé. Un actif déjà affecté à un fournisseur que vous laissez de côté conserve son affectation et les cours enregistrés, et n’en reçoit pas de nouveaux. Un fournisseur laissé de côté n’est jamais interrogé pour les taux de change : une paire prend ses taux depuis sa route suivante, et ils sont enregistrés sous le nom du fournisseur qui les a fournis.
- Les paramètres partagés par plusieurs fournisseurs ou enrichisseurs (comme une clé API) disparaissent avec le dernier qui les lit.

---

## 🔎 Facultatif : recherche web pour les nouveaux actifs {: #optional-web-search-for-new-assets }

Lorsque vous créez un actif, y compris depuis l’assistant d’importation de courtiers, et que la recherche propre à un fournisseur ne trouve rien, LibreFolio peut trouver la page de l’actif au moyen d’une recherche web via la bibliothèque [`ddgs`](https://pypi.org/project/ddgs/). Elle est activée par défaut et n’est jamais utilisée pour les mises à jour de cours.

**Où** : dans le fichier `.env` de LibreFolio : décommentez une ligne de `.env.example` pour en modifier une. Toutes sont facultatives. Redémarrez ensuite LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

| Variable | Valeur par défaut | Ce qu’elle fait |
| --- | --- | --- |
| `LIBREFOLIO_WEB_LINK_FINDER_ENABLED` | `1` | `0` désactive la recherche web ; la recherche propre aux fournisseurs continue de fonctionner. |
| `LIBREFOLIO_WEB_LINK_FINDER_ENGINE` | `ddgs` | `ddgs` ne nécessite aucune configuration. `apikey` est réservé à un service de recherche payant et ne renvoie encore aucun résultat. |
| `LIBREFOLIO_WEB_LINK_FINDER_DDGS_REGION` | `wt-wt` | Région de recherche. `wt-wt` (monde entier) évite que les sites nationaux tels que Borsa Italiana soient relégués. Exemples : `it-it`, `us-en`. |
| `LIBREFOLIO_WEB_LINK_FINDER_DDGS_BACKEND` | `auto` | Moteurs que `ddgs` interroge : `auto` les fait tourner pour une couverture maximale ; une liste comme `google,bing,duckduckgo` donne des résultats plus stables. |
| `LIBREFOLIO_WEB_LINK_FINDER_TIMEOUT` | `6` | Limite de durée d’une recherche, en secondes : au moins `1`. Toute autre valeur signifie la valeur par défaut. |
| `LIBREFOLIO_WEB_LINK_FINDER_MAX` | `5` | Nombre maximal de liens renvoyés par une recherche : un nombre entier, au moins `1`. Toute autre valeur signifie la valeur par défaut. |
| `LIBREFOLIO_WEB_LINK_FINDER_API_KEY` | _vide_ | Clé pour le moteur `apikey`. `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` la lit plutôt dans un fichier : voir [Secrets](configuration_secrets/secrets.md#secrets). |

??? tip "🔁 Les résultats changent d’une tentative à l’autre — lorsqu’un actif connu n’est parfois pas trouvé"

    Avec `auto`, chaque recherche peut atteindre des moteurs différents, donc la même requête peut donner de meilleurs ou de moins bons résultats d’une tentative à l’autre. Réessayez une fois, ou définissez `LIBREFOLIO_WEB_LINK_FINDER_DDGS_BACKEND=google,bing,duckduckgo`.

---

## 🔗 Voir aussi

- 📄 **[Configuration](configuration/index.md)** — Créer le fichier `.env`, Options principales, Paramètres définis par les outils, …
- 📄 **[Configuration : secrets et paramètres des plugins](configuration_secrets/index.md)** — Secrets, Paramètres des plugins
- 📄 **[Configuration : vérifications et protections](configuration_security/index.md)** — Vérifications au démarrage, Protections du navigateur, Arrêt du serveur
