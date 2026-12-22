# 💻 Utilisateurs en ligne de commande {: #manage-users }

Les commandes `user` de `dev.py` gèrent les comptes et les invitations sur le serveur : pour un serveur sans navigateur, ou pour
dépasser la [limite d’utilisateurs](../../configuration_accounts/user_limit.md#user-limit). Dans l’application, le même travail se fait dans
**Paramètres › Administration › Utilisateurs** ([Utilisateurs et invitations](../index.md)).

**Où :** sur l’hôte, ou dans Docker avec le serveur en cours d’exécution : la première ou la deuxième forme de
[Où exécuter les commandes](../../cli_tools/index.md). Ces commandes écrivent directement dans la base de données, elles fonctionnent donc aussi pendant que
le serveur est en cours d’exécution.

| Commande | Ce qu’elle fait |
|---|---|
| `user create`, `user list` | [Créer un compte, lister les comptes](create.md#create-and-list-users) |
| `user invite` | [Afficher un lien d’invitation](invite.md#invite) |
| `user reset`, `user deactivate`, `user activate` | [Définir un mot de passe, verrouiller un compte ou le laisser rentrer](reset_lock.md#reset-a-password-or-lock-an-account) |
| `user reset-link` | [Afficher un lien de réinitialisation de mot de passe](reset_link.md#reset-link) |
| `user setup-link` | [Un nouveau lien de configuration pour l’administrateur initial](setup_link.md#setup-link) |
| `user owner-link` | [Renvoyer son lien au propriétaire d’une instance gérée](owner_link.md#owner-link) |
| `user set-email` | [Changer l’adresse e-mail d’un compte](set_email.md#set-email) |
| `user reassign-owner` | [Rendre une instance gérée à son propriétaire](reassign_owner.md#reassign-owner) |
| `user promote`, `user demote` | [Accorder ou retirer les droits d’administrateur](admin_rights.md#grant-or-remove-administrator-rights) |
| `user reset-onboarding` | [Redémarrer les guides d’un utilisateur](reset_onboarding.md#reset-onboarding) |

La ligne de commande ne supprime aucun compte et ne révoque aucune invitation : les deux se font dans l’application
([Supprimer un compte](../delete.md), [Liens de compte](../account_links.md#revoke-link)).
