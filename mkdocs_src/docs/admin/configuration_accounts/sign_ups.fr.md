# 👥 Comptes et inscriptions {: #accounts }

**Où** : dans le fichier `.env` de LibreFolio, section **Accounts** de `.env.example` : décommentez une ligne pour la définir. Toutes sont
facultatives ; une valeur vide équivaut à une variable non définie, et ce sont les [Paramètres globaux](../settings/index.md) qui décident.

Trois autres variables créent l’[administrateur initial](initial_admin.md#initial-admin) d’une nouvelle instance, pour les installations
réalisées avec un script et Docker Compose.

## `LIBREFOLIO_REGISTRATION` {: #librefolio-registration }

Qui peut créer un compte : `open` (tout le monde), `invite` (uniquement avec un lien d’invitation) ou `disabled` (personne). Dans
l’application : **Inscription**, dans les Paramètres globaux. Voir [Qui peut s’inscrire](../settings/registration.md#registration).

**Valeur par défaut** : non définie : le paramètre **Inscription** décide.

- Non définie : sur une nouvelle instance, le mode est **Sur invitation**, sauf si un administrateur l’a modifié. Définie : cette valeur l’emporte,
  et le paramètre global ne peut pas être modifié depuis l’application. La casse et les espaces autour de la valeur n’ont pas d’importance.
- Quelle que soit la valeur, le premier compte d’une nouvelle instance peut être créé depuis la page de connexion, avec
  **S’inscrire ici**, et devient l’administrateur ([Qui peut s’inscrire](../settings/registration.md)) ; avec
  `LIBREFOLIO_ADMIN_EMAIL`, LibreFolio crée directement cet administrateur à la place
  ([L’administrateur initial](initial_admin.md#initial-admin)).
- `open` affiche également aux administrateurs qui ouvrent l’application depuis une adresse hors du réseau local un avertissement
  qui nomme cette variable ([L’avertissement lié à l’inscription ouverte](../settings/registration.md#open-registration-warning)).
- Avec un [fournisseur de connexion](sso.md#sso), le même mode décide qui obtient un compte depuis celui-ci
  ([La première connexion d’une personne](sso_people.md#first-sign-in)).

## `LIBREFOLIO_MAX_USERS` {: #librefolio-max-users }

Le nombre maximal de comptes que l’instance peut contenir. Voir [Quand l’instance est pleine](user_limit.md#user-limit).

**Valeur par défaut** : non définie : aucune limite.

Un nombre entier, au moins `1` ; toute autre valeur (`0`, `abc`, `-3`, `1.5`) empêche le serveur de démarrer.

Les comptes actifs comptent, tout comme chaque invitation jusqu’à son utilisation, sa révocation ou son expiration, chaque compte en attente de
la vérification de son e-mail tant que son lien est valide, et l’[administrateur initial](initial_admin.md#initial-admin) tant qu’il
attend son initialisation ; les comptes désactivés ne comptent pas.

## `LIBREFOLIO_DEFAULT_LANGUAGE` {: #librefolio-default-language }

La langue des comptes qui n’en ont pas choisi, et des e-mails destinés aux personnes qui n’ont pas encore de compte : `en`,
`it`, `fr` ou `es`, quelle que soit la casse. Dans l’application : **Langue par défaut**, dans les
[Paramètres globaux](../settings/what_each_setting.md#setting-default-language).

**Valeur par défaut** : non définie : le paramètre **Langue par défaut** décide ; sur une nouvelle instance, l’anglais.

La variable s’applique jusqu’à ce qu’un administrateur enregistre ce paramètre pour la première fois ; à partir de ce premier enregistrement, la valeur de
l’administrateur l’emporte, même si elle revient à la valeur par défaut.

## `LIBREFOLIO_DEFAULT_CURRENCY` {: #librefolio-default-currency }

La devise avec laquelle les nouveaux comptes démarrent : un code ISO 4217 que LibreFolio connaît, tel que `EUR`, `USD` ou `CHF`, quelle que soit la
casse. Dans l’application : **Devise par défaut**, dans les [Paramètres globaux](../settings/what_each_setting.md#setting-default-currency).

**Valeur par défaut** : non définie : le paramètre **Devise par défaut** décide ; sur une nouvelle instance, `EUR`.

Même règle que pour `LIBREFOLIO_DEFAULT_LANGUAGE` : elle s’applique jusqu’à ce que le paramètre soit enregistré pour la première fois.

## `LIBREFOLIO_DEFAULT_TIMEZONE` {: #librefolio-default-timezone }

Le fuseau horaire de l’application, celui dans lequel sont lues les heures du [planificateur de données de marché](../settings/scheduler.md#market-data-scheduler) :
un nom IANA tel que `Europe/Rome` ou `America/New_York`. Dans l’application : **Fuseau horaire**, dans la
configuration du planificateur.

**Valeur par défaut** : non définie : le paramètre **Fuseau horaire** décide ; sur une nouvelle instance, `UTC`.

Même règle que pour `LIBREFOLIO_DEFAULT_LANGUAGE` : elle s’applique jusqu’à ce que le paramètre soit enregistré pour la première fois. Le serveur
lui-même fonctionne toujours en UTC.

## `LIBREFOLIO_PUBLIC_URL` {: #librefolio-public-url }

L’adresse à laquelle vos utilisateurs ouvrent LibreFolio, avec `http://` ou `https://`, par exemple `https://librefolio.example.com` :
le préfixe des liens d’invitation et de réinitialisation du mot de passe, et des liens contenus dans les e-mails. Voir
[E-mails avec un lien](../email_flows/public_url.md#public-url).

**Valeur par défaut** : non définie.

Qui l’utilise :

- l’onglet [Utilisateurs](../users/index.md) de Paramètres › Administration : les boîtes de dialogue d’invitation et de réinitialisation du mot de passe préremplissent
  leur champ **Adresse du serveur** avec cette valeur ; sans elle, avec l’adresse utilisée par le navigateur de l’administrateur.
  L’administrateur peut la modifier, et le navigateur vérifie ensuite que ce LibreFolio répond à cette adresse ;
- la [ligne de commande](../users/command_line/index.md) : elle la place devant les liens d’invitation et de réinitialisation du mot de passe qu’elle
  affiche ; sans elle, elle n’affiche que le chemin (`/invite#token=…`) et vous ajoutez l’adresse vous-même ;
- le [fournisseur de connexion](sso.md#sso) : l’adresse vers laquelle il renvoie les personnes ;
- les e-mails contenant un lien, sans fallback sur l’adresse du navigateur : sans elle, aucun e-mail d’invitation,
  aucun e-mail contenant le lien de réinitialisation du mot de passe et aucun e-mail de mot de passe oublié
  ([E-mail](../email/index.md)).

Une adresse qui contient un nom d’utilisateur ou un mot de passe est refusée : LibreFolio fonctionne comme si elle n’était pas définie.

## `LIBREFOLIO_LOGIN_LIMIT` {: #librefolio-login-limit }

La limitation des connexions échouées. `off` uniquement pour une instance de test. Voir [Connexions échouées](login_limit.md#login-limit).

**Valeur par défaut** : `on`.

`on` ou `off`, quelle que soit la casse, espaces autour de la valeur compris. Toute autre valeur, `true`, `1` et `yes` compris, empêche
le serveur de démarrer.

## ❌ Une valeur incorrecte {: #wrong-value }

Deux comportements :

- **`LIBREFOLIO_REGISTRATION` et `LIBREFOLIO_PUBLIC_URL` n’empêchent pas le serveur de démarrer**, contrairement aux
  [options principales](../configuration/index.md). LibreFolio reste du côté sûr et écrit l’erreur
  `Invalid account configuration` dans le journal la première fois que chaque processus serveur a besoin de la valeur.

    **Avec un [fournisseur de connexion](sso.md#variables) défini**, un `LIBREFOLIO_PUBLIC_URL` absent ou incorrect arrête bien le serveur.

    Dans `problem`, la variable et sa valeur ; une adresse qui contient un `@` n’est pas affichée, car elle peut porter un nom d’utilisateur
    ou un mot de passe. Dans `consequence`, ce que cela coûte tant que vous ne corrigez pas :

    | Valeur incorrecte | Ce que fait LibreFolio | `consequence` dans le journal |
    | --- | --- | --- |
    | `LIBREFOLIO_REGISTRATION` autre qu’un des trois modes | L’inscription est fermée et le paramètre global reste verrouillé | `registration stays closed until it is fixed` |
    | `LIBREFOLIO_PUBLIC_URL` sans `http://` ou `https://`, ou avec un nom d’utilisateur ou un mot de passe | Ignorée, comme si elle n’était pas définie (voir [qui l’utilise](#librefolio-public-url)). La [ligne de commande](../users/command_line/index.md) indique pourquoi sous chaque lien ; lorsque l’e-mail fonctionne, le journal de démarrage contient aussi un [avertissement](../configuration_security/startup_checks.md#startup-checks) | `links show the bare path until it is fixed` |

- **Les cinq autres empêchent le serveur de démarrer** avec une valeur que leur section n’autorise pas, comme le fait une valeur inutilisable
  de l’[administrateur initial](initial_admin.md#initial-admin).

    L’erreur se trouve dans la sortie de la console du serveur (`docker compose logs librefolio` avec Docker) et nomme la variable
    et la valeur : `LIBREFOLIO_LOGIN_LIMIT='yes': expected on or off`,
    `LIBREFOLIO_MAX_USERS='abc': expected a whole number of at least 1`.

Corrigez la valeur, puis redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.
