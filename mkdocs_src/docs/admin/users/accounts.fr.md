# 👤 Comptes {: #accounts }

Une ligne par compte, du plus ancien au plus récent. Cliquez sur une ligne pour ouvrir ses actions, à nouveau pour les fermer ; les badges à côté du nom d'utilisateur indiquent dans quel état se trouve le compte.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users" alt="La ligne d'un compte ouverte, avec ses actions"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

L'avatar est l'image que l'utilisateur a choisie dans son [Profil](../../user/settings/profile/index.md) ; sans avatar, la première lettre du nom d'utilisateur. Votre propre ligne n'a aucune action : elle renvoie vers **Profil**, où vous modifiez vos informations ou [supprimez votre compte](../../user/settings/profile/index.md).

---

## 🏷️ Les badges {: #badges }

| Badge | Signification |
|---|---|
| **Vous** | Votre propre compte |
| **Admin** | Un administrateur : il gère l'instance, ses paramètres, ses utilisateurs et ses invitations |
| **Désactivé** | Le compte ne peut pas se connecter et ne prend aucune place |
| **Protégé** | Le propriétaire payant d'une instance gérée : personne ne peut le désactiver, le rétrograder ou le supprimer, réinitialiser son mot de passe ni le déconnecter. Affiché à côté des autres badges |
| **En attente de configuration** | L'[administrateur initial](../configuration_accounts/initial_admin.md#initial-admin), pas encore actif : personne n'a utilisé son lien de configuration, ni ne l'a configuré autrement. À la place de **Désactivé** : voir [En attente de son lien de configuration](waiting.md#pending-setup) |
| **En attente de vérification** | Un compte qui n'a pas encore ouvert le lien de vérification envoyé à son adresse, même après l'expiration du lien. Il ne peut pas se connecter et prend une place tant que le lien est actif. À la place de **Désactivé** : voir [Comptes en attente de leur e-mail](waiting.md#waiting) |
| **Changement d'e-mail en attente** | Le compte a demandé une nouvelle adresse depuis son [Profil](../../user/settings/profile/email-change.md#email-change-verified) et attend le lien qui lui a été envoyé : l'e-mail affiché dans la ligne est encore l'ancien. Ajouté à côté des autres badges, quel que soit l'état du compte. Son lien se trouve dans [Liens de compte](account_links.md#account-links), où vous pouvez le révoquer ; vous ne pouvez pas confirmer à la place de l'utilisateur |
| **Sans accès** | Avec un [fournisseur de connexion](../configuration_accounts/sso.md#sso) : le compte ne peut pas **se connecter** : il n'a ni mot de passe utilisable ni association au fournisseur. Il peut être encore connecté, avec une session ouverte avant. Créez un [lien pour revenir](reset_links.md#way-back), ou utilisez **Déconnecter partout** |

---

## 🚪 Comment un compte se connecte {: #ways-in }

Avec un [fournisseur de connexion](../configuration_accounts/sso.md#sso) défini, la ligne ouverte indique comment la personne entre : avec le mot de passe, depuis le fournisseur, avec les deux, ou pas du tout. **Dernière connexion SSO** est la dernière fois depuis le fournisseur.

Pour garder quelqu'un dehors, **Désactivez** le compte : le retirer seulement du fournisseur ne suffit pas ([Quand une personne s'en va](../configuration_accounts/sso_people.md#person-leaves)).

---

## ⚙️ Ce que fait chaque action {: #actions }

| Action | Ce qu'elle fait | Demande confirmation |
|---|---|---|
| **Désactiver** | Le compte ne peut plus se connecter et est déconnecté de tous les appareils. Les courtiers et les transactions restent ; sa place est libérée. Uniquement pour un compte actif | ✅ |
| **Réactiver** | Le compte peut à nouveau se connecter, avec ses données ; les anciennes sessions ne reviennent pas. Il reprend une place, il a donc besoin d'une place libre, sauf s'il est [en attente de son e-mail](waiting.md#waiting) avec un lien actif (la place est déjà comptée). Pour un compte désactivé, y compris celui en attente de son e-mail, mais pas pour l'administrateur initial [en attente de son lien de configuration](waiting.md#pending-setup) | — |
| **Annuler le lien de configuration** | Le lien de configuration de l'administrateur initial [en attente de sa configuration](waiting.md#pending-setup) cesse de fonctionner, y compris celui déjà remis ; le compte continue d'attendre un nouveau lien. Uniquement pour ce compte, à la place de **Réactiver** : voir [Annuler son lien de configuration](waiting.md#cancel-setup) | ✅ |
| **Rendre administrateur** | Le compte gère aussi l'instance : paramètres, utilisateurs et invitations | ✅ |
| **Retirer administrateur** | Le compte reste, en tant qu'utilisateur ordinaire, et est déconnecté de tous les appareils | ✅ |
| **Lien de réinitialisation du mot de passe** | Un lien pour choisir un nouveau mot de passe : voir [Liens de réinitialisation du mot de passe](reset_links.md#reset-links) | Sa propre boîte de dialogue |
| **Déconnecter partout** | Le compte est déconnecté de tous les appareils et doit se reconnecter sur chacun. Il reste actif | ✅ |
| **Redémarrer les guides** | La prochaine fois que LibreFolio est ouvert, la [Configuration d'accueil](../../user/getting-started/welcome.md#welcome-setup) et tous les guides recommencent, comme pour un nouveau compte. Les données et les préférences restent | ✅ |
| **Supprimer** | Supprime définitivement le compte : voir [Supprimer un compte](delete.md#delete) | Sa propre boîte de dialogue |

---

## 🔒 Lorsqu'une action est désactivée {: #action-off }

LibreFolio désactive les actions que le serveur refuserait et explique pourquoi sous les boutons :

| Le panneau indique | Désactivé | Ce que vous pouvez faire |
|---|---|---|
| *C'est le seul administrateur actif : il ne peut être ni désactivé ni rétrogradé.* | **Désactiver**, **Retirer administrateur** | Rendre d'abord un autre compte administrateur |
| *L'instance est pleine : libérez une place pour le réactiver.* | **Réactiver** | Désactiver ou supprimer un autre compte, ou révoquer une invitation ; la commande `user activate` de la ligne de commande passe outre la limite |
| *Un administrateur doit être rétrogradé avant de pouvoir être supprimé.* | **Supprimer** | **Retirer administrateur** d'abord, puis **Supprimer** |
| *Il attend sa configuration : il conserve son rôle jusque-là.* | **Retirer administrateur**, pour l'administrateur initial [en attente de son lien de configuration](waiting.md#pending-setup) | [Annuler son lien de configuration](waiting.md#cancel-setup), ou **Supprimer** le compte, sans **Retirer administrateur** au préalable |
| *Ce compte administrateur s'active via son lien de configuration. Si le lien est perdu, exécutez « dev.py user setup-link » sur le serveur, ou demandez à votre hébergeur.* | Pas de **Réactiver** : **Annuler le lien de configuration** à sa place | Faire utiliser son lien de configuration, ou en donner un nouveau : voir [En attente de son lien de configuration](waiting.md#pending-setup) |
| *Ce compte est protégé : personne ne peut le désactiver, le rétrograder ou le supprimer.* | **Désactiver**, **Annuler le lien de configuration**, **Retirer administrateur**, **Supprimer**, **Lien de réinitialisation du mot de passe**, **Déconnecter partout** | Rien : le serveur les refuse pour le compte **Protégé** |

- 👑 L'instance conserve toujours un administrateur actif. Votre propre ligne n'a aucune action : pour vous retirer, rendez un autre compte administrateur, puis demandez-lui de retirer vos droits.

---

## 🔤 Noms d'utilisateur contenant un @ {: #usernames-with-at }

Un nouveau nom d'utilisateur ne peut pas contenir `@` : à la connexion, LibreFolio interprète tout ce qui contient un `@` comme une adresse e-mail. L'inscription, un changement de nom d'utilisateur dans le Profil et `user create` sur la [ligne de commande](command_line/index.md) le refusent ; un `LIBREFOLIO_ADMIN_USERNAME` contenant un `@` empêche le serveur de démarrer ([L'administrateur initial](../configuration_accounts/initial_admin.md#initial-admin)).

Les espaces, les lettres accentuées et les signes tels que `.`, `_`, `-` ou `+` sont acceptés.

??? info "Données d'une version précédente"

    Un compte créé par une version antérieure peut avoir un `@` dans son nom d'utilisateur, par exemple `anna@example.com` :

    - 🏷️ le nom d'utilisateur reste tel quel : rien ne le renomme. L'utilisateur peut le modifier dans son propre [Profil](../../user/settings/profile/index.md), pour un nom sans `@` ;
    - 🔑 le compte se connecte avec sa propre adresse e-mail. Le nom d'utilisateur fonctionne à la connexion uniquement tant qu'aucun compte ne l'a comme adresse e-mail : une adresse saisie désigne le compte qui la possède ;
    - 📧 aucun autre compte ne peut prendre ce nom d'utilisateur comme adresse e-mail, quelles que soient les majuscules : l'inscription, le Profil, `user create` et `user set-email` le refusent avec *E-mail déjà enregistré*. Le compte lui-même peut le prendre comme sa propre adresse.
