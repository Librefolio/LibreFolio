# 👥 Utilisateurs et invitations

Un administrateur gère les comptes de l'instance — qui peut se connecter, qui est administrateur, qui est invité — dans un seul onglet.

**Où :** **Paramètres › Administration › Utilisateurs**. Identique sur chaque installation.

---

## 🧭 Ouvrir l'onglet {: #open-the-tab }

1. Ouvrez **Paramètres** (icône d'engrenage dans la barre latérale), puis **Administration**, puis l'onglet **Utilisateurs**, à côté de **Paramètres globaux**.

    Seuls les administrateurs voient cet onglet.

L'onglet comporte trois parties : les **places** occupées, en haut ; les **Comptes** ; les **Liens de compte**. Après chaque modification, il recharge ses listes : il affiche toujours ce que le serveur détient.

!!! tip "💻 Sur un serveur sans navigateur"

    La [ligne de commande](cli_tools.md) effectue la plupart de ces tâches, sur le serveur, dans le dossier de LibreFolio :

    ```bash
    pipenv run ./dev.py user invite
    pipenv run ./dev.py user reset-link <username>
    pipenv run ./dev.py user deactivate <username>
    pipenv run ./dev.py user activate <username>
    pipenv run ./dev.py user promote <username>
    pipenv run ./dev.py user demote <username>
    pipenv run ./dev.py user reset-onboarding <username>
    ```

    Avec Docker, la commande s'exécute dans le conteneur : « Où exécuter les commandes » dans [Outils en ligne de commande](cli_tools.md).
    La ligne de commande va aussi au-delà de la limite d'utilisateurs. Elle ne peut pas supprimer un compte ni révoquer une invitation.

---

## 📏 Places {: #places }

L'en-tête compte les places occupées : **3 / 10 comptes** avec une limite d'utilisateurs, **3 comptes** sans.

| Prend une place | |
|---|---|
| Compte actif | ✅ |
| Invitation ouverte | ✅ |
| Compte [en attente de son e-mail](#waiting) | ✅ tant que son lien est actif |
| Administrateur initial [en attente de son lien de configuration](#pending-setup) | ✅ |
| Compte désactivé | ❌ |

**Où la limite est définie :** dans le fichier `.env` de LibreFolio, avec `LIBREFOLIO_MAX_USERS` : « Quand l'instance est pleine » dans [Variables d'environnement](configuration_accounts.md#user-limit).

Lorsque **Inviter** est désactivé :

| Raison | Ce que dit l'onglet | Ce que vous pouvez faire |
|---|---|---|
| 🚫 L'instance est pleine | Une bannière : *L'instance est pleine : aucune nouvelle invitation tant que vous n'avez pas désactivé ou supprimé un compte, ni révoqué une invitation.* Même un compte désactivé ne peut pas être réactivé, sauf s'il est [en attente de son e-mail](#waiting) avec un lien actif | Désactiver ou supprimer un compte, ou révoquer une invitation |
| 🔒 Le paramètre global **Inscription** est **Fermée** | Il vous indique de le modifier dans [Paramètres globaux](settings.md), « Qui peut s'inscrire » | Le modifier là-bas, ou dans [Qui peut s'inscrire](#registration) ci-dessous |
| 🔒 Le serveur ferme l'inscription avec `LIBREFOLIO_REGISTRATION` | Il nomme la variable | Seule la configuration du serveur peut la rouvrir |

### 🚪 Qui peut s'inscrire {: #registration }

**Où :** le sélecteur **Qui peut s'inscrire**, à côté de **Inviter**. C'est le paramètre global **Inscription**, le même que dans [Paramètres globaux](settings.md) (« Qui peut s'inscrire »).

1. Choisissez **Ouverte**, **Sur invitation** ou **Fermée**.

    Le choix est enregistré immédiatement, sans bouton **Enregistrer**, et l'onglet relit le paramètre.

- ⚠️ Seule **Ouverte** vous demande de confirmer d'abord : elle laisse entrer quiconque atteint la page de connexion. Si vous annulez, le mode reste tel qu'il était.
- 🔒 Si le serveur définit le mode avec `LIBREFOLIO_REGISTRATION`, le sélecteur est désactivé et l'onglet nomme la variable.

---

## 👤 Comptes {: #accounts }

Une ligne par compte, du plus ancien au plus récent : avatar, nom d'utilisateur avec ses badges, e-mail, date de création. L'avatar est l'image que l'utilisateur a choisie dans son [Profil](../user/settings/profile.md) ; sans avatar, la première lettre du nom d'utilisateur dans un cercle.

| Badge | Signification |
|---|---|
| **Vous** | Votre propre compte |
| **Admin** | Un administrateur : il gère l'instance, ses paramètres, ses utilisateurs et ses invitations |
| **Désactivé** | Le compte ne peut pas se connecter et ne prend aucune place |
| **Protégé** | Le propriétaire payant d'une instance gérée : personne ne peut le désactiver, le rétrograder ou le supprimer, réinitialiser son mot de passe ni le déconnecter. Affiché à côté des autres badges |
| **En attente de configuration** | L'[administrateur initial](configuration_accounts.md#initial-admin), pas encore actif : personne n'a utilisé son lien de configuration, ni ne l'a configuré autrement. À la place de **Désactivé** : voir [En attente de son lien de configuration](#pending-setup) |
| **En attente de vérification** | Un compte qui n'a pas encore ouvert le lien de vérification envoyé à son adresse, même après l'expiration du lien. Il ne peut pas se connecter et prend une place tant que le lien est actif. À la place de **Désactivé** : voir [Comptes en attente de leur e-mail](#waiting) |
| **Changement d'e-mail en attente** | Le compte a demandé une nouvelle adresse depuis son [Profil](../user/settings/profile.md#email-change-verified) et attend le lien qui lui a été envoyé : l'e-mail affiché dans la ligne est encore l'ancien. Ajouté à côté des autres badges, quel que soit l'état du compte. Son lien se trouve dans [Liens de compte](#account-links), où vous pouvez le révoquer ; vous ne pouvez pas confirmer à la place de l'utilisateur |

**Où se trouvent les actions :** cliquez sur une ligne pour les ouvrir, à nouveau pour les fermer. Votre propre ligne n'en a aucune : elle indique *Ceci est votre compte. Gérez-le depuis :* avec un lien vers **Profil**, où vous modifiez vos informations ou [supprimez votre compte](../user/settings/profile.md).

### ⚙️ Ce que fait chaque action {: #actions }

| Action | Ce qu'elle fait | Demande confirmation |
|---|---|---|
| **Désactiver** | Le compte ne peut plus se connecter et est déconnecté de tous les appareils. Les courtiers et les transactions restent ; sa place est libérée. Uniquement pour un compte actif | ✅ |
| **Réactiver** | Le compte peut à nouveau se connecter, avec ses données ; les anciennes sessions ne reviennent pas. Il reprend une place, il a donc besoin d'une place libre, sauf s'il est [en attente de son e-mail](#waiting) avec un lien actif (la place est déjà comptée). Pour un compte désactivé, y compris celui en attente de son e-mail, mais pas pour l'administrateur initial [en attente de son lien de configuration](#pending-setup) | — |
| **Annuler le lien de configuration** | Le lien de configuration de l'administrateur initial [en attente de sa configuration](#pending-setup) cesse de fonctionner, y compris celui déjà remis ; le compte continue d'attendre un nouveau lien. Uniquement pour ce compte, à la place de **Réactiver** : voir [Annuler son lien de configuration](#cancel-setup) | ✅ |
| **Rendre administrateur** | Le compte gère aussi l'instance : paramètres, utilisateurs et invitations | ✅ |
| **Retirer administrateur** | Le compte reste, en tant qu'utilisateur ordinaire, et est déconnecté de tous les appareils | ✅ |
| **Lien de réinitialisation du mot de passe** | Un lien pour choisir un nouveau mot de passe : voir [Liens de réinitialisation du mot de passe](#reset-links) | Sa propre boîte de dialogue |
| **Déconnecter partout** | Le compte est déconnecté de tous les appareils et doit se reconnecter sur chacun. Il reste actif | ✅ |
| **Redémarrer les guides** | La prochaine fois que LibreFolio est ouvert, la [Configuration d'accueil](../user/getting-started.md#welcome-setup) et tous les guides recommencent, comme pour un nouveau compte. Les données et les préférences restent | ✅ |
| **Supprimer** | Supprime définitivement le compte : voir [Supprimer un compte](#delete) | Sa propre boîte de dialogue |

### 🔒 Lorsqu'une action est désactivée {: #action-off }

LibreFolio désactive les actions que le serveur refuserait et explique pourquoi sous les boutons :

| Le panneau indique | Désactivé | Ce que vous pouvez faire |
|---|---|---|
| *C'est le seul administrateur actif : il ne peut être ni désactivé ni rétrogradé.* | **Désactiver**, **Retirer administrateur** | Rendre d'abord un autre compte administrateur |
| *L'instance est pleine : libérez une place pour le réactiver.* | **Réactiver** | Désactiver ou supprimer un autre compte, ou révoquer une invitation ; la commande `user activate` de la ligne de commande passe outre la limite |
| *Un administrateur doit être rétrogradé avant de pouvoir être supprimé.* | **Supprimer** | **Retirer administrateur** d'abord, puis **Supprimer** |
| *Il attend sa configuration : il conserve son rôle jusque-là.* | **Retirer administrateur**, pour l'administrateur initial [en attente de son lien de configuration](#pending-setup) | [Annuler son lien de configuration](#cancel-setup), ou **Supprimer** le compte, sans **Retirer administrateur** au préalable |
| *Ce compte administrateur s'active via son lien de configuration. Si le lien est perdu, exécutez « dev.py user setup-link » sur le serveur, ou demandez à votre hébergeur.* | Pas de **Réactiver** : **Annuler le lien de configuration** à sa place | Faire utiliser son lien de configuration, ou en donner un nouveau : voir [En attente de son lien de configuration](#pending-setup) |
| *Ce compte est protégé : personne ne peut le désactiver, le rétrograder ou le supprimer.* | **Désactiver**, **Annuler le lien de configuration**, **Retirer administrateur**, **Supprimer**, **Lien de réinitialisation du mot de passe**, **Déconnecter partout** | Rien : le serveur les refuse pour le compte **Protégé** |

- 👑 L'instance conserve toujours un administrateur actif. Votre propre ligne n'a aucune action : pour vous retirer, rendez un autre compte administrateur, puis demandez-lui de retirer vos droits.

### ⏳ Comptes en attente de leur e-mail {: #waiting }

Avec **Exiger la vérification de l'e-mail** activé ([Paramètres globaux](settings.md)), un nouveau compte attend que son propriétaire confirme l'adresse avec le lien que LibreFolio lui envoie par e-mail. Jusque-là :

- 🏷️ la ligne affiche **En attente de vérification** au lieu de **Désactivé**, même après l'expiration du lien. Survolez l'icône d'information à côté du badge, ou cliquez dessus, pour l'indice : *Son propriétaire n'a pas encore ouvert le lien de vérification : la connexion propose d'en envoyer un nouveau. Réactiver laisse le compte entrer immédiatement, sans l'e-mail* ;
- 📏 il prend une place tant que son lien est actif, soit pendant les 24 heures suivant l'envoi du dernier lien ;
- ✅ **Réactiver** le laisse entrer immédiatement : il peut se connecter, et les liens déjà envoyés cessent de fonctionner. Tant que le lien est actif, aucune place libre n'est nécessaire (la sienne est déjà comptée) : cela fonctionne même sur une instance pleine, comme le fait `user activate` sur la [ligne de commande](cli_tools.md), sans avertissement de limite. Si le lien a expiré, une place libre est nécessaire, comme pour tout compte désactivé ;
- 🗑️ **Supprimer** le supprime, comme tout compte ;
- ⛔ l'onglet n'offre pas de **Désactiver** pour un compte qui n'est pas actif. Sur le serveur, `user deactivate`, ou l'API administrateur (`PATCH /api/v1/users/{id}` avec `is_active: false`), le conserve mais met fin à l'attente : ses liens cessent de fonctionner, sa place est libérée, la ligne affiche de nouveau **Désactivé**, et il ne peut se connecter qu'une fois réactivé.

Fonctionnement de la vérification et ses limites : [Vérification de l'e-mail](email_flows.md#verification).

### 👑 En attente de son lien de configuration {: #pending-setup }

Lorsque LibreFolio crée l'administrateur de `LIBREFOLIO_ADMIN_EMAIL` au premier démarrage, le compte attend, inactif, que quelqu'un ouvre son lien de configuration et choisisse le mot de passe, ou le configure d'une autre manière (ci-dessous) : [L'administrateur initial](configuration_accounts.md#initial-admin). Jusque-là :

- 🏷️ la ligne affiche **En attente de configuration** au lieu de **Désactivé**, même après l'expiration du lien ou son [annulation](#cancel-setup) ;
- 📏 il prend une place, comme un compte actif ;
- ⛔ le panneau n'a pas de **Réactiver** : personne ne connaît son mot de passe, et l'activer empêcherait aussi le lien de configuration de fonctionner. À sa place se trouve **Annuler le lien de configuration** ([ci-dessous](#cancel-setup)), avec la raison du [tableau ci-dessus](#action-off) ;
- 🔒 **Retirer administrateur** est désactivé, avec sa raison ([tableau ci-dessus](#action-off)). Pour arrêter le lien déjà remis, annulez-le ; pour arrêter complètement le compte, supprimez-le ;
- 🗑️ **Supprimer** ne nécessite pas de **Retirer administrateur** au préalable, contrairement à tout autre administrateur ;
- les autres actions sont celles de tout compte désactivé.

Le serveur refuse de l'activer ou de le rétrograder : `PATCH /api/v1/users/{id}` avec `is_active: true`, ou avec `is_superuser: false`, répond `409`, code `PENDING_SETUP`, et ne change rien. Si une telle modification atteint quand même le serveur, par exemple depuis une liste chargée auparavant, l'onglet indique *Cet administrateur attend sa configuration : il ne peut être ni réactivé ni rétrogradé ici.* `GET /api/v1/users` le marque avec `pending_setup: true`.

**Un nouveau lien de configuration.** Cette version n'a pas de bouton pour en créer un.

**Où :** sur le serveur, dans le dossier de LibreFolio :

```bash
pipenv run ./dev.py user setup-link
```

La commande affiche le lien : « Un nouveau lien de configuration pour l'administrateur initial » dans [Outils en ligne de commande](cli_tools.md). Une fois utilisé, le compte est actif comme tout autre.

**Configurer d'une autre manière, sans son lien.** Le compte cesse également d'attendre de cette façon :

| Où | Comment | Résultat |
|---|---|---|
| Sur le serveur | `user activate` | La ligne de commande ne le refuse pas, contrairement à l'onglet, et n'affiche aucun avertissement de limite : le compte détient déjà sa place. Son mot de passe reste celui que personne ne connaît, jusqu'à ce que `user reset` ou un lien de réinitialisation lui en donne un |
| Sur le serveur | `user reset` | Un mot de passe est attribué. Le compte reste inactif jusqu'à son activation |
| Dans son panneau, ou sur le serveur | Un [lien de réinitialisation du mot de passe](#reset-links) utilisé : depuis **Lien de réinitialisation du mot de passe**, ou affiché par `user reset-link` | Comme ci-dessus : inactif jusqu'à son activation |

Dès lors, tout lien de configuration cesse de fonctionner : la page de configuration indique *Ce lien a été retiré.*, et `user setup-link` ne trouve aucun administrateur en attente. L'onglet l'affiche comme tout autre compte : **Désactivé** jusqu'à ce qu'il soit actif, avec **Réactiver**, et `GET /api/v1/users` le marque avec `pending_setup: false`. Il ne prend plus de place, donc **Réactiver** nécessite une place libre. Un lien de réinitialisation que personne n'utilise le laisse en attente, comme le fait l'[annulation de son lien de configuration](#cancel-setup).

### 🚫 Annuler son lien de configuration {: #cancel-setup }

Lorsque le lien est allé à la mauvaise personne, ou que quelqu'un d'autre a pu le voir (un e-mail transféré, le journal du serveur).

**Où :** la ligne du compte **En attente de configuration**, bouton **Annuler le lien de configuration**. Sur le serveur, `user deactivate` sur ce compte annule le lien de la même manière.

1. Ouvrez la ligne et cliquez sur **Annuler le lien de configuration**.

    La boîte de dialogue demande *Annuler le lien de configuration de {username} ?* et explique : *Le lien déjà remis cesse de fonctionner. Le compte continue d'attendre sa configuration : un nouveau lien provient de « dev.py user setup-link » sur le serveur, ou de votre hébergeur.*

2. Cliquez sur **Annuler le lien**.

    Un message confirme : *Le lien de configuration de {username} ne fonctionne plus.*

Ce qui se passe :

- 🔗 tous les liens de configuration du compte cessent de fonctionner, y compris celui déjà remis : quiconque l'ouvre lit *Ce lien a été retiré.* et ne peut pas configurer le compte ;
- ⏳ le compte continue d'attendre : la ligne affiche toujours **En attente de configuration**, il conserve sa place, et il ne peut pas être réactivé ici ;
- 🔁 pour laisser entrer l'administrateur, donnez un nouveau lien avec `user setup-link` sur le serveur (ci-dessus). Redémarrer le serveur avec le même `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` ne donne aucun nouveau lien : l'instance a déjà vu ce jeton. Chaque démarrage consigne un avertissement indiquant que le lien de configuration a été retiré, et demande d'exécuter `dev.py user setup-link` ou de définir un nouveau jeton.

Cas particuliers :

| Cas | Ce qui se passe |
|---|---|
| L'administrateur a terminé sa configuration après le chargement de votre liste | Rien à annuler : LibreFolio ne change rien et indique *Cet administrateur a terminé sa configuration entre-temps : rien n'a été modifié.* L'onglet se recharge : la ligne affiche un administrateur actif, avec **Désactiver** à la place de **Annuler le lien de configuration** ; son propriétaire s'est connecté |
| Vous voulez supprimer le compte | **Supprimer** ([Supprimer un compte](#delete)), sans **Retirer administrateur** au préalable. Le compte est supprimé avec ses liens de configuration, la place est libérée et plus personne n'attend de configuration : `user setup-link` ne trouve personne, et les variables `LIBREFOLIO_ADMIN_*` ne créent rien aux démarrages suivants, puisque l'instance possède des comptes |
| Vous voulez le supprimer, mais la configuration a été terminée entre-temps | Rien n'est supprimé : la boîte de dialogue indique *Un administrateur doit être rétrogradé avant de pouvoir être supprimé.*, car il est désormais un administrateur actif |

### 🔤 Noms d'utilisateur contenant un @ {: #usernames-with-at }

Un nouveau nom d'utilisateur ne peut pas contenir `@` : à la connexion, LibreFolio interprète tout ce qui contient un `@` comme une adresse e-mail. L'inscription, un changement de nom d'utilisateur dans le Profil et `user create` sur la [ligne de commande](cli_tools.md) le refusent ; un `LIBREFOLIO_ADMIN_USERNAME` contenant un `@` empêche le serveur de démarrer (« L'administrateur initial » dans [Variables d'environnement](configuration_accounts.md#initial-admin)). Les espaces, les lettres accentuées et les signes tels que `.`, `_`, `-` ou `+` sont acceptés.

??? info "Données d'une version précédente"

    Un compte créé par une version antérieure peut avoir un `@` dans son nom d'utilisateur, par exemple `anna@example.com` :

    - 🏷️ le nom d'utilisateur reste tel quel : rien ne le renomme. L'utilisateur peut le modifier dans son propre [Profil](../user/settings/profile.md), pour un nom sans `@` ;
    - 🔑 le compte se connecte avec sa propre adresse e-mail. Le nom d'utilisateur fonctionne à la connexion uniquement tant qu'aucun compte ne l'a comme adresse e-mail : une adresse saisie désigne le compte qui la possède ;
    - 📧 aucun autre compte ne peut prendre ce nom d'utilisateur comme adresse e-mail, quelles que soient les majuscules : l'inscription, le Profil, `user create` et `user set-email` le refusent avec *E-mail déjà enregistré*. Le compte lui-même peut le prendre comme sa propre adresse.

---

## ✉️ Invitations {: #invitations }

**Où :** **Utilisateurs**, bouton **Inviter**. Sur le serveur : `pipenv run ./dev.py user invite` ([ligne de commande](cli_tools.md)).

1. Cliquez sur **Inviter**.

2. Facultatif : saisissez leur adresse dans **E-mail (facultatif)**.

    Ce n'est qu'une indication de la personne à qui l'invitation est destinée : le lien fonctionne pour quiconque l'ouvre. La liste des invitations l'affiche, et le formulaire d'inscription en part, modifiable.

3. Cochez **Administrateur** si le nouveau compte doit gérer l'instance.

4. Cliquez sur **Créer le lien**.

    *Partagez ce lien : il fonctionne une fois, pendant 7 jours.* Vérifiez l'[adresse du serveur](#server-address), cliquez sur **Copier** et envoyez le lien vous-même (message ou e-mail), ou laissez LibreFolio l'envoyer : [Envoyer par e-mail](#send-by-email).

5. Cliquez sur **Terminé**.

    L'invitation apparaît dans [Liens de compte](#account-links). La personne ouvre le lien et crée le compte avec le nom d'utilisateur, l'e-mail et le mot de passe qu'elle choisit : [Premiers pas](../user/getting-started.md) montre ce qu'elle voit.

- 🔗 Le lien n'est affiché qu'une seule fois, au moment où vous le créez. S'il est perdu, révoquez l'invitation et créez-en une nouvelle.
- 📏 Une invitation prend une place dès sa création jusqu'à son utilisation, sa révocation ou son expiration ; le compte qu'elle crée prend ensuite cette place.
- 🔤 Une adresse e-mail n'appartient qu'à un seul compte, quelles que soient les majuscules (`Anna@example.com` est `anna@example.com`), mais seules les lettres A à Z sont comparées de cette façon : `Émile@example.com` et `émile@example.com` sont deux adresses différentes.

---

## 🔑 Liens de réinitialisation du mot de passe {: #reset-links }

Lorsque quelqu'un a oublié son mot de passe, envoyez-lui un lien pour en choisir un nouveau lui-même. Avec l'e-mail, il peut aussi en demander un depuis la page de connexion : [Mots de passe oubliés](email_flows.md#forgot-password).

**Où :** la ligne du compte, bouton **Lien de réinitialisation du mot de passe**. Sur le serveur : `pipenv run ./dev.py user reset-link <username>` ([ligne de commande](cli_tools.md)).

1. Ouvrez la ligne et cliquez sur **Lien de réinitialisation du mot de passe**.

    La boîte de dialogue explique : *Un lien à usage unique pour définir un nouveau mot de passe, valable 30 minutes. Les liens créés auparavant pour ce compte cessent de fonctionner.*

2. Cliquez sur **Créer le lien**.

3. Vérifiez l'[adresse du serveur](#server-address), cliquez sur **Copier** et envoyez le lien, ou cliquez sur **Envoyer par e-mail** ([Envoyer par e-mail](#send-by-email)). Puis **Terminé**.

    La personne ouvre le lien et choisit le mot de passe : [Premiers pas](../user/getting-started.md).

- ⏱️ Le lien fonctionne une fois, pendant 30 minutes ; seul le lien le plus récent d'un compte est valide.
- 🔒 Il cesse également de fonctionner dès que la personne change son mot de passe ou son adresse e-mail, ou lorsque vous exécutez `user reset` ou `user set-email` sur la [ligne de commande](cli_tools.md).
- 🚪 La création du lien ne déconnecte personne. Lorsque la personne définit le nouveau mot de passe, le compte est déconnecté de tous les appareils.
- 🔗 Le lien n'est affiché qu'une seule fois : s'il est perdu, créez-en un nouveau.

---

## 📋 Liens de compte {: #account-links }

Tous les liens à usage unique de l'instance, et leur état : invitations, liens de réinitialisation du mot de passe, vérifications d'e-mail, lien de configuration du premier administrateur, changement d'e-mail du propriétaire d'une instance gérée, et les changements d'adresse que les utilisateurs ont demandés depuis leur Profil. Le lien lui-même n'apparaît jamais ici : il n'est affiché qu'une seule fois, au moment de sa création.

**Où :** **Utilisateurs**, la section **Liens de compte**, sous les comptes.

| Colonne | Ce qu'elle affiche |
|---|---|
| **Type** | *Invitation*, *Réinitialisation du mot de passe*, *Vérification de l'e-mail*, *Configuration de l'administrateur* ou *Changement d'e-mail* |
| **Pour** | Le compte sur lequel le lien agit ; pour une invitation, l'adresse qui y est inscrite, ou *Quiconque possède le lien* ; un badge **Admin** lorsque l'invitation crée un administrateur |
| **Créé par** | L'administrateur qui l'a créé ; *—* lorsque LibreFolio ou la personne l'a demandé (une vérification, une réinitialisation depuis la page de connexion) |
| **Créé**, **Expire** | Date et heure |
| **État** | *Ouvert* ; *Utilisé*, avec quand et par qui ; *Expiré* ; *Révoqué*, avec quand |

Les liens ouverts figurent dans le premier tableau. Les liens clos — utilisés, expirés ou révoqués — se trouvent dans la section **Liens clos**, repliée : cliquez dessus pour l'ouvrir. Chaque tableau trie par colonne (cliquez sur son en-tête), filtre par colonne (l'entonnoir dans son en-tête), masque ou affiche des colonnes (l'œil) et pagine les longues listes.

**Révoquer**, dans le menu (⋮) d'un lien ouvert, le retire après une confirmation : le lien cesse immédiatement de fonctionner, et une invitation libère sa place. Les invitations, les liens de réinitialisation du mot de passe, les vérifications d'e-mail et les changements d'adresse qu'un utilisateur a demandés depuis son Profil peuvent être révoqués ici : révoquer le dernier changement d'adresse annule la demande, et le compte conserve son adresse. Le lien de configuration de l'administrateur en attente est annulé depuis son compte ([Annuler son lien de configuration](#cancel-setup)) ; le changement d'e-mail du propriétaire suit l'adresse définie par l'hôte, et n'est pas révoqué ici.

---

## 🌐 L'adresse du serveur d'un lien {: #server-address }

Les liens d'invitation et de réinitialisation du mot de passe s'affichent dans le même panneau :

- **Adresse du serveur** : le début du lien. Remplie avec `LIBREFOLIO_PUBLIC_URL` lorsque le serveur le définit, sinon avec l'adresse que votre navigateur utilise actuellement. *Modifiez-la si vos utilisateurs accèdent à LibreFolio à une autre adresse* : par exemple vous êtes sur `http://192.168.1.10:6040` chez vous, vos utilisateurs passent par `https://librefolio.example.com`.
- **Lien** : l'adresse du serveur suivie du chemin du lien. **Copier** le place dans le presse-papiers ; si le navigateur refuse, le lien est sélectionné afin que vous puissiez le copier à la main. *Valable jusqu'au …* donne son expiration.

Lorsque vous modifiez l'adresse, une demi-seconde après que vous avez cessé de taper, le navigateur vérifie que **cette** instance répond à cette adresse, et pas n'importe quel serveur : il charge `<address>/api/v1/auth/address-probe.png?nonce=…`. L'adresse saisie elle-même n'est pas vérifiée.

| Message | Signification |
|---|---|
| *Vérification que ce LibreFolio répond à cette adresse…* | La vérification est en cours |
| *Cette instance répond à cette adresse.* | Le lien atteint ce LibreFolio |
| *Quelque chose répond à cette adresse, mais pas cette instance : vérifiez avant de partager.* | Un autre LibreFolio y répond : probablement pas l'adresse que vous vouliez |
| *Cette adresse n'a pas pu être vérifiée depuis ce navigateur : vous pouvez tout de même partager le lien.* | Le navigateur n'a pas chargé l'image. Rien n'y répond (une adresse erronée ou fermée, ou pas de réponse en 8 secondes) ; une page `https://` vérifie une adresse `http://`, ce que le navigateur bloque ; une page sur une adresse publique vérifie une adresse locale, ce que certains navigateurs bloquent ou n'autorisent qu'après avoir demandé votre permission ; une instance bloquée ne sert pas l'image ; ou un LibreFolio plus ancien répond, ce qui ne peut pas être vérifié |
| *Saisissez une adresse commençant par http:// ou https://, sans ? ni #.* | Ce n'est pas une adresse : **Copier** reste désactivé jusqu'à ce que vous la corrigiez |

Quel que soit le résultat, sauf une adresse qui n'en est pas une, vous pouvez copier le lien : la vérification n'est qu'un conseil. De retour sur l'adresse saisie, le message disparaît. Fonctionnement : [Sonde d'adresse](../developer/architecture/security/address-probe.md#address-probe), pour les développeurs.

!!! tip "🌐 Définissez l'adresse une fois pour toutes"

    **Où :** dans le fichier `.env` de LibreFolio, l'adresse que vos utilisateurs ouvrent :

    ```bash
    LIBREFOLIO_PUBLIC_URL=https://librefolio.example.com
    ```

    Le panneau part de là : « Comptes et inscriptions » dans [Variables d'environnement](configuration_accounts.md#accounts). La [ligne de commande](cli_tools.md) la place également devant les liens qu'elle affiche.

---

## 📧 Envoyer par e-mail {: #send-by-email }

Condition : e-mail **Prêt** et `LIBREFOLIO_PUBLIC_URL` défini sur une adresse que LibreFolio peut utiliser ([E-mails avec un lien](email_flows.md#public-url)). Alors les deux boîtes de dialogue de lien proposent **Envoyer par e-mail** sous le lien. Sans e-mail, le bouton n'est pas là : copiez le lien.

| | Invitation | Lien de réinitialisation du mot de passe |
|---|---|---|
| **Destinataire** | **Envoyer à** part de l'adresse inscrite dans l'invitation ; vous pouvez la modifier. Vide, l'e-mail va à l'adresse de l'invitation ; s'il n'y en a pas, la boîte de dialogue demande une adresse | Aucun champ : il va à l'adresse du compte, et uniquement tant que le compte est actif |
| **Langue** | **Langue de l'e-mail** : la **Langue par défaut** de l'instance, sauf si vous en choisissez une autre | La langue du compte |

- 🌐 **Le lien dans l'e-mail commence par `LIBREFOLIO_PUBLIC_URL`**, quel que soit le contenu de l'**Adresse du serveur** ci-dessus : la boîte de dialogue le précise.
- 📨 **Le résultat** s'affiche dans la boîte de dialogue : *Envoyé à …* avec l'adresse et la langue de l'e-mail, et un rappel que le destinataire doit aussi vérifier le dossier de spam s'il n'arrive pas ; ou la raison pour laquelle l'e-mail n'est pas parti ([Erreurs d'envoi](email_troubleshooting.md#sending-errors)).

Règles et limites : [Liens envoyés par un administrateur](email_flows.md#admin-links).

---

## 🗑️ Supprimer un compte {: #delete }

**Où :** la ligne du compte, bouton **Supprimer**. Pour un administrateur, **Retirer administrateur** d'abord ; pas pour l'administrateur initial [en attente de son lien de configuration](#cancel-setup), que vous supprimez directement. La ligne de commande ne supprime pas les comptes.

La suppression suit la même règle que la suppression de son propre compte ([Profil](../user/settings/profile.md)) :

1. Pour un compte actif, la boîte de dialogue propose d'abord **Désactiver** comme alternative.

    Cela conserve tous les courtiers et toutes les transactions et peut être annulé ; le compte ne se connecte simplement plus.

2. La boîte de dialogue montre ce que la suppression emporterait :

    - **Supprimés, avec toutes leurs transactions et fichiers** : les courtiers dont le compte est l'unique propriétaire, chacun avec son nombre de transactions. Ils sont supprimés aussi pour les utilisateurs avec qui il les partageait. S'il n'y en a aucun : *Aucun courtier n'est supprimé* ;
    - **Courtiers partagés qui restent (seul l'accès disparaît)** : les autres courtiers que le compte peut ouvrir, avec son rôle sur chacun ;
    - un avertissement lorsque des transactions sur d'autres courtiers sont des moitiés de transferts avec les courtiers supprimés : elles restent, sans l'autre moitié. Un transfert reçu devient un ajustement à son coût ; un transfert envoyé vers l'un de ces courtiers devient un ajustement qui retire les actifs du courtier qui les a envoyés, sans valeur : leur coût compte comme une perte réalisée sur ce courtier ([Modifier ou supprimer un courtier](../user/brokers/index.md)).

3. Saisissez le nom d'utilisateur du compte, puis cliquez sur **Supprimer définitivement**.

    Le compte, ses paramètres et les courtiers listés sont supprimés immédiatement.

!!! danger "La suppression d'un compte est irréversible"

    Quiconque est connecté avec ce compte est déconnecté à la requête suivante. Si la suppression échoue pour une raison technique, rien n'est supprimé. Si la boîte de dialogue ne peut pas charger ce que la suppression emporterait, elle ne vous laisse pas supprimer : fermez-la et réessayez.

Fonctionnement de la règle : [Suppression d'un compte](../developer/architecture/access_control/account_deletion.md#admin-account-deletion), pour les développeurs.

---

## 🔗 Voir aussi

- 📝 **[Variables d'environnement](configuration_accounts.md#accounts)** — « Comptes et inscriptions » : `LIBREFOLIO_MAX_USERS`, `LIBREFOLIO_REGISTRATION` et `LIBREFOLIO_PUBLIC_URL`
- ⚙️ **[Paramètres globaux](settings.md)** — « Qui peut s'inscrire » : le paramètre **Inscription**
- 🛠️ **[Outils en ligne de commande](cli_tools.md)** — « Gérer les utilisateurs » : la plupart de ces tâches, sans navigateur
- 👤 **[Profil](../user/settings/profile.md)** — Votre propre compte et comment le supprimer
- 🧑‍💻 Pour les développeurs : **[API administrateur](../developer/architecture/access_control/admin_api.md#admin-user-api)** et **[Composants des paramètres](../developer/frontend/components/features/settings/users.md#userstab)**
