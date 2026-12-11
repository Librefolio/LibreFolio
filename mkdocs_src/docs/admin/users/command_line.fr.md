# 👤 Gérer les utilisateurs {: #manage-users }

**Sur l’hôte** ou **dans Docker avec le serveur en cours d’exécution** (première ou deuxième forme du tableau ci-dessus) : ces commandes écrivent directement dans la base de données, elles fonctionnent donc aussi pendant que le serveur est en cours d’exécution.

Dans l’application, les administrateurs gèrent les comptes et les invitations dans **Paramètres › Administration › Utilisateurs** ([Utilisateurs et invitations](index.md)). La ligne de commande sert pour un serveur sans navigateur, ou pour dépasser la [limite d’utilisateurs](../configuration_accounts/user_limit.md#user-limit).

---

## ➕ Créer et lister les utilisateurs {: #create-and-list-users }

```bash
# Créer un compte administrateur
pipenv run ./dev.py user create <username> <email> <password>

# Créer un compte ordinaire
pipenv run ./dev.py user create <username> <email> <password> --role user

# Lister tous les utilisateurs : ID, nom d’utilisateur, e-mail, actif, administrateur
pipenv run ./dev.py user list
```

`user list` affiche, pour chaque compte : ID, nom d’utilisateur, e-mail, actif, administrateur.

- 👑 `user create` crée un **administrateur** ; avec `--role user`, un compte ordinaire. Les personnes peuvent aussi s’inscrire elles-mêmes : **S’inscrire ici** sur la page de connexion tant que **Inscription** est **Ouverte** (sur une nouvelle instance, également jusqu’à ce que le premier compte existe), ou avec un [lien d’invitation](#invite) ([Qui peut s’inscrire](../settings/registration.md#registration)).
- 🔒 Mot de passe : mêmes règles que dans l’application et l’API. Au moins 8 caractères, avec une lettre majuscule, une lettre minuscule, un chiffre et un symbole. Les lettres et les chiffres de tout alphabet comptent (`É`, `é`) ; un symbole est tout caractère qui n’est ni une lettre, ni un chiffre, ni un espace (`!`, `_`, `€`). Un mot de passe invalide ne change rien : la commande affiche `Password does not meet security requirements:` et une ligne par règle non respectée, en commençant par le code de la règle (`digit: the password must contain a digit`), puis quitte avec le code de sortie `1`.
- 🔤 Nom d’utilisateur : 3 à 50 caractères, sans `@` (à la connexion, tout ce qui contient `@` est lu comme une adresse e-mail). Les espaces, les lettres accentuées, `.`, `_`, `-`, `+` sont acceptés. Erreurs, chacune avec le code de sortie `1` et sans rien modifier : `A username cannot contain @: the sign-in reads it as an email address` ; `A username must be 3 to 50 characters long` ; `Username already taken` ; `Email already registered` si un autre compte a cette adresse, ou si l’adresse est le nom d’utilisateur d’un autre compte ([`user set-email`](#set-email)), quelles que soient les majuscules.
- 📏 À la [limite d’utilisateurs](../configuration_accounts/user_limit.md#user-limit), `user create` avertit `The instance is at its limit (LIBREFOLIO_MAX_USERS: 5 of 5 places taken): the command line creates the account anyway`, puis crée le compte : la ligne de commande est le moyen de dépasser la limite.

---

## ✉️ Inviter une personne {: #invite }

```bash
# Un lien d’invitation pour un compte ordinaire
pipenv run ./dev.py user invite

# Une invitation pour un administrateur, avec une note indiquant à qui elle est destinée
pipenv run ./dev.py user invite --admin --email anna@example.com
```

La commande affiche un lien qui fonctionne une seule fois, pendant 7 jours : envoyez-le à la personne, qui l’ouvre et crée son propre compte avec le nom d’utilisateur, l’adresse e-mail et le mot de passe de son choix ([ce qu’elle voit](../../user/getting-started/register.md#invitation-link)).

- 👑 `--admin` : le nouveau compte est un administrateur ; sans cette option, un compte ordinaire.
- ✉️ `--email` : sert uniquement à indiquer à qui l’invitation est destinée ; la personne peut s’inscrire avec une autre adresse.
- 🌐 Avec [`LIBREFOLIO_PUBLIC_URL`](../configuration_accounts/sign_ups.md#accounts) définie, le lien est complet (`https://librefolio.example.com/invite#token=…`). Sans elle, la commande affiche uniquement le chemin, `/invite#token=…`, et rappelle qu’il faut placer l’adresse du serveur devant (`http://192.168.1.10:6040`). Si la variable est définie mais ne correspond pas à une adresse `http://` ou `https://`, le rappel indique `LIBREFOLIO_PUBLIC_URL is not valid (…)`, avec la raison. Cela vaut pour tous les liens de cette page.
- 🔒 La partie secrète vient après `#` : les navigateurs ne l’envoient jamais au serveur, elle n’apparaît donc pas dans les journaux du serveur ni du proxy. Envoyez le lien dans son intégralité.
- 🚪 Les invitations fonctionnent avec **Inscription** **Ouverte** ou **Sur invitation**. Avec **Fermée**, la commande s’arrête avec `Registration is disabled: invitations cannot be created` et quitte avec le code de sortie `1` ; les liens déjà envoyés ne fonctionnent pas non plus.
- 📏 Une invitation occupe une place de la [limite d’utilisateurs](../configuration_accounts/user_limit.md#user-limit) jusqu’à ce qu’elle soit utilisée, révoquée ou expirée. À la limite, la commande avertit, puis crée quand même l’invitation.
- ⏳ Aucune commande n’annule une invitation : un lien que personne n’a utilisé expire après 7 jours. Pour l’annuler plus tôt, utilisez **Révoquer** dans l’onglet [Utilisateurs](account_links.md#account-links), ou passez par l’API : `GET /api/v1/users/account-links` liste tous les liens de compte avec leur état, `DELETE /api/v1/users/account-links/<id>` révoque un lien ouvert.

---

## 🔑 Réinitialiser un mot de passe ou verrouiller un compte {: #reset-a-password-or-lock-an-account }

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
- 📏 À la [limite d’utilisateurs](../configuration_accounts/user_limit.md#user-limit), `activate` sur un compte désactivé avertit `… the command line reactivates the account anyway`, puis le réactive. Aucun avertissement pour un compte qui occupe déjà sa place : un compte en attente de son e-mail avec un lien actif, ou l’administrateur initial en attente de son lien de configuration.
- 📬 Lorsque la vérification par e-mail est activée, `activate` fait entrer immédiatement un compte en attente de son e-mail et `deactivate` met fin à l’attente : dans les deux cas, ses liens de vérification cessent de fonctionner (*Vérification par e-mail* dans [E-mail](../email/index.md)).
- 🏁 Sur l’[administrateur initial](../configuration_accounts/initial_admin.md#initial-admin) encore en attente de son lien de configuration, `reset` et `activate` le configurent sans le lien et mettent définitivement fin à l’attente : ses liens de configuration sont invalidés, y compris celui de `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`, et ni [`user setup-link`](#setup-link) ni un nouveau `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` ne lui en donne un autre. `activate` seul laisse un compte actif dont personne ne connaît le mot de passe, jusqu’à ce que `reset` ou un [lien de réinitialisation](#reset-link) lui en donne un ; `reset` seul le laisse inactif, jusqu’à ce que vous interveniez avec `activate`.
- 🚫 Sur ce même administrateur en attente, `deactivate` ne configure rien : il annule le lien de configuration, comme le fait **Annuler le lien de configuration** dans [Utilisateurs et invitations](waiting.md#cancel-setup). Il affiche `✅ User '<username>' deactivated` ; tous les liens de configuration du compte sont invalidés, y compris celui de `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`, et le compte continue d’attendre : [`user setup-link`](#setup-link) lui en redonne un, tout comme un **nouveau** `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` au démarrage suivant. En revanche, le même jeton ne lui en redonne pas lors d’un redémarrage : l’instance l’a déjà vu.
- 💬 L’écran **Mot de passe oublié ?** de l’application affiche cette commande pour les deux installations : pour Docker, la ligne `docker compose exec librefolio sh -c 'exec gosu …' sh user reset …` (celle de [`docker exec`](../docker_advanced/commands.md#docker-exec), exécutée en tant qu’utilisateur du serveur, et non root) ; pour l’hôte, `./dev.py user reset …`, après `pipenv shell` ou avec `pipenv run` devant. Lorsque l’instance peut envoyer un lien de réinitialisation par e-mail, l’écran n’affiche que le formulaire d’e-mail, sans les commandes ([Mots de passe oubliés](../email_flows/forgot_password.md#forgot-password)).

---

## 🔗 Envoyer un lien de réinitialisation de mot de passe {: #reset-link }

```bash
pipenv run ./dev.py user reset-link <username>
```

La commande affiche un lien : la personne l’ouvre et choisit elle-même le nouveau mot de passe, au lieu de recevoir celui que vous avez choisi avec `user reset` ([ce qu’elle voit](../../user/getting-started/sign-in.md#password-reset-link)).

- ⏱️ Le lien fonctionne une seule fois, pendant 30 minutes. Un nouveau lien pour le même compte annule les précédents ; un changement du mot de passe ou de l’adresse e-mail du compte — dans le profil de l’utilisateur, ou avec `user reset` ou `user set-email` — les annule tous.
- 🚪 Une fois le nouveau mot de passe défini, chaque appareil connecté est déconnecté, comme avec `user reset`. La création du lien ne déconnecte personne.
- 🌐 Lien complet avec `LIBREFOLIO_PUBLIC_URL`, chemin seul (`/reset-password#token=…`) sans elle ([comme pour les invitations](#invite)).

---

## 🔁 Un nouveau lien de configuration pour l’administrateur initial {: #setup-link }

```bash
pipenv run ./dev.py user setup-link
```

La commande affiche un nouveau lien de configuration pour l’administrateur créé à partir de `LIBREFOLIO_ADMIN_EMAIL` au premier démarrage ([L’administrateur initial](../configuration_accounts/initial_admin.md#initial-admin)), tant que personne n’a utilisé le sien : la personne l’ouvre, choisit le mot de passe et est connectée. Utilisez cette commande lorsque le lien a expiré, a été perdu ou a été annulé.

- ⏱️ Le lien fonctionne une seule fois, pendant 72 heures. Les liens de configuration précédents sont invalidés, y compris celui de `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`.
- 🚫 Après une annulation — **Annuler le lien de configuration** dans [Utilisateurs et invitations](waiting.md#cancel-setup), ou `user deactivate` sur l’administrateur en attente — l’administrateur attend toujours : cette commande lui donne un nouveau lien.
- 📮 Après une nouvelle adresse pour l’administrateur en attente — `LIBREFOLIO_ADMIN_EMAIL` modifiée avant un redémarrage, ou [`user set-email`](#set-email) — ses liens, envoyés à l’ancienne adresse, sont invalidés : cette commande lui donne un lien pour la nouvelle. La même adresse avec d’autres majuscules parmi les lettres A-Z ne constitue pas un changement : le lien continue de fonctionner.
- 🔚 S’il a été configuré d’une autre manière — `user activate`, ou un mot de passe issu de `user reset` ou d’un [lien de réinitialisation](#reset-link) —, l’administrateur n’attend plus : ses liens sont invalidés définitivement et la commande s’arrête avec l’erreur ci-dessous.
- 🌐 Lien complet avec `LIBREFOLIO_PUBLIC_URL`, chemin seul (`/setup#token=…`) sans elle ([comme pour les invitations](#invite)).
- 📧 La commande affiche uniquement le lien : elle n’envoie aucun e-mail.
- ❌ Sans administrateur en attente, la commande s’arrête avec `No administrator account is waiting for its setup link` et quitte avec le code de sortie `1`. De même si l’administrateur termine la configuration pendant que la commande s’exécute : la commande vérifie à nouveau juste avant d’émettre le lien et n’en donne aucun à un compte déjà configuré.

---

## 📧 Changer l’adresse e-mail d’un compte {: #set-email }

```bash
pipenv run ./dev.py user set-email <username> <new_email>
```

Le même changement que celui effectué en saisissant une nouvelle adresse e-mail dans le [Profil](../../user/settings/profile/email-change.md#email-change) de l’utilisateur, sans son mot de passe : pour une personne qui ne peut pas changer elle-même son adresse, ou pour séparer deux comptes qui en partagent une ([Deux comptes avec la même adresse e-mail](../cli_tools/email_case_conflict.md#email-case-conflict)).

- 🔤 Une adresse n’appartient qu’à un seul compte, quelles que soient les majuscules : `Anna@example.com` et `anna@example.com` sont la même adresse. Seules les lettres A-Z sont comparées ainsi, pas les lettres accentuées : `Émile@example.com` et `émile@example.com` sont deux adresses différentes.
- 🚪 Une nouvelle adresse déconnecte le compte de tous les appareils, annule tous les liens de réinitialisation de mot de passe et tous les liens de changement d’adresse e-mail en attente, et est enregistrée comme non vérifiée ; le compte peut toujours se connecter. Elle ne touche pas au mot de passe. La même adresse avec d’autres majuscules change seulement son écriture : personne n’est déconnecté et elle reste vérifiée.
- 👑 Sur l’administrateur initial encore en attente de son lien de configuration, la nouvelle adresse invalide aussi ce lien : le compte attend toujours, et [`user setup-link`](#setup-link) lui en donne un nouveau. Tant que `LIBREFOLIO_ADMIN_EMAIL` est définie, chaque démarrage du serveur redonne cette adresse au compte en attente : modifiez aussi la variable, sinon le démarrage suivant rétablit l’ancienne adresse et invalide également le nouveau lien.
- ❌ Refusé, avec le code de sortie `1` et sans rien modifier : une adresse qu’un autre compte possède déjà, quelles que soient les majuscules (`Email already registered`) ; une adresse qui est le nom d’utilisateur d’un autre compte, quelles que soient les majuscules (même erreur : un compte créé par une version antérieure peut avoir un `@` dans son nom d’utilisateur, [Noms d’utilisateur avec un @](accounts.md#usernames-with-at), et si ce nom est devenu l’adresse de quelqu’un, la connexion, qui lit d’abord une adresse, ne trouverait plus ce compte) ; une adresse invalide (`Not an email address`) ; un nom d’utilisateur inconnu (`User '<username>' not found`). Le nom d’utilisateur du compte lui-même n’est pas un obstacle : il peut devenir son adresse.

---

## 🗝️ Rendre une instance gérée à son propriétaire {: #reassign-owner }

```bash
pipenv run ./dev.py user reassign-owner <username>
```

Pour une instance `managed` dont l’adresse du propriétaire a été confirmée par erreur, ou qui a été reprise : le compte `<username>` devient le propriétaire, avec l’adresse de `LIBREFOLIO_ADMIN_EMAIL`. C’est le même traitement qu’une restauration applique au compte du propriétaire.

- 👑 Le compte prend l’adresse de `LIBREFOLIO_ADMIN_EMAIL`, devient un administrateur actif et l’unique propriétaire : la marque de propriétaire de tout autre compte est effacée.
- 🔑 Son mot de passe cesse de fonctionner et ses sessions se terminent ; tous les liens du compte sont annulés, y compris les [liens de réinitialisation](#reset-link).
- 📧 Un lien de réinitialisation de mot de passe est envoyé par e-mail à cette adresse : le propriétaire l’ouvre et choisit un mot de passe. La commande n’affiche jamais le lien. Si l’e-mail ne peut pas être envoyé, le lien se trouve uniquement dans l’avertissement *Password-reset link for the instance owner* que la commande écrit dans son terminal ; transmettez-le au propriétaire, ou affichez-en un autre avec [`user reset-link`](#reset-link).
- ❌ Refusé, avec le code de sortie `1` et sans rien modifier : une instance qui n’est pas `managed` (`This instance is not managed (LIBREFOLIO_PROFILE): the command is for managed instances only`) ; `LIBREFOLIO_ADMIN_EMAIL` non définie (`LIBREFOLIO_ADMIN_EMAIL is not set: it holds the address the owner must have`) ; un nom d’utilisateur inconnu (`User '<username>' not found`) ; un autre compte qui possède déjà cette adresse, ou qui l’a comme nom d’utilisateur (`Another account already has the address of LIBREFOLIO_ADMIN_EMAIL, or has it as its username: free it first with user set-email`) : libérez-la d’abord avec [`user set-email`](#set-email).

---

## 👑 Accorder ou retirer les droits d’administrateur {: #grant-or-remove-administrator-rights }

```bash
pipenv run ./dev.py user promote <username>
pipenv run ./dev.py user demote <username>
```

Une rétrogradation déconnecte le compte de tous les appareils.

- 👑 `demote` refuse le dernier administrateur actif : `User '<username>' is the last active administrator: promote another user first`, code de sortie `1`.
- 🏁 `demote` refuse aussi l’[administrateur initial](../configuration_accounts/initial_admin.md#initial-admin) encore en attente de son lien de configuration, qui conserve son rôle jusque-là : `User '<username>' is the initial administrator waiting for its setup: it keeps its role until then; deactivate it to cancel its setup link, or delete it from Settings › Administration › Users`, code de sortie `1`, sans rien modifier. Pour annuler son lien : `user deactivate` ([ci-dessus](#reset-a-password-or-lock-an-account)). Pour supprimer le compte : supprimez-le dans [Utilisateurs et invitations](delete.md#delete), sans rétrogradation préalable. La ligne de commande ne supprime aucun compte.

---

## 🧭 Redémarrer les guides d’un utilisateur {: #reset-onboarding }

```bash
# Tous les guides, la configuration d’accueil incluse
pipenv run ./dev.py user reset-onboarding <username>

# Un seul guide
pipenv run ./dev.py user reset-onboarding <username> --flow intro_tour
```

La prochaine fois que l’utilisateur ouvre LibreFolio, la configuration d’accueil et les guides recommencent, comme lors de sa première visite ; les données et les préférences de l’utilisateur sont conservées. `--flow` redémarre un seul guide : `pipenv run ./dev.py user reset-onboarding --help` liste les noms (`welcome`, `intro_tour`, `import_guide`…).
