# 🔑 Liens de réinitialisation du mot de passe {: #reset-links }

Lorsque quelqu'un a oublié son mot de passe, envoyez-lui un lien pour en choisir un nouveau lui-même. Avec l'e-mail, il peut aussi en demander un depuis la page de connexion : [Mots de passe oubliés](../email_flows/forgot_password.md#forgot-password).

**Où :** la ligne du compte, bouton **Lien de réinitialisation du mot de passe**. Sur le serveur : `pipenv run ./dev.py user reset-link <username>` ([ligne de commande](command_line/index.md)).

1. Ouvrez la ligne et cliquez sur **Lien de réinitialisation du mot de passe**.

    La boîte de dialogue explique : *Un lien à usage unique pour définir un nouveau mot de passe, valable 30 minutes. Les liens créés auparavant pour ce compte cessent de fonctionner.*

2. Cliquez sur **Créer le lien**.

3. Vérifiez l'[adresse du serveur](share_link.md#server-address), cliquez sur **Copier** et envoyez le lien, ou cliquez sur **Envoyer par e-mail** ([Envoyer par e-mail](share_link.md#send-by-email)). Puis **Terminé**.

    La personne ouvre le lien et choisit le mot de passe : [Premiers pas](../../user/getting-started/index.md).

- ⏱️ Le lien fonctionne une fois, pendant 30 minutes ; seul le lien le plus récent d'un compte est valide.
- 🔒 Il cesse également de fonctionner dès que la personne change son mot de passe ou son adresse e-mail, ou lorsque vous exécutez `user reset` ou `user set-email` sur la [ligne de commande](command_line/index.md).
- 🚪 La création du lien ne déconnecte personne. Lorsque la personne définit le nouveau mot de passe, le compte est déconnecté de tous les appareils.
- 🔗 Le lien n'est affiché qu'une seule fois : s'il est perdu, créez-en un nouveau.
