# 🗝️ Rendre une instance gérée à son propriétaire {: #reassign-owner }

```bash
pipenv run ./dev.py user reassign-owner <username>
```

Pour une instance `managed` dont l’adresse du propriétaire a été confirmée par erreur, ou qui a été reprise : le compte `<username>` devient le propriétaire, avec l’adresse de `LIBREFOLIO_ADMIN_EMAIL`. C’est le même traitement qu’une restauration applique au compte du propriétaire.

- 👑 Le compte prend l’adresse de `LIBREFOLIO_ADMIN_EMAIL`, devient un administrateur actif et l’unique propriétaire : la marque de propriétaire de tout autre compte est effacée.
- 🔑 Son mot de passe cesse de fonctionner et ses sessions se terminent ; tous les liens du compte sont annulés, y compris les [liens de réinitialisation](reset_link.md#reset-link).
- 📧 Un lien de réinitialisation de mot de passe est envoyé par e-mail à cette adresse : le propriétaire l’ouvre et choisit un mot de passe. La commande n’affiche jamais le lien.

  Si l’e-mail ne peut pas être envoyé, le lien se trouve uniquement dans l’avertissement *Password-reset link for the instance owner* que la commande écrit dans son terminal ; transmettez-le au propriétaire, ou affichez-en un autre avec [`user reset-link`](reset_link.md#reset-link).
- ❌ Refusé, avec le code de sortie `1` et sans rien modifier :
    - une instance qui n’est pas `managed` : `This instance is not managed (LIBREFOLIO_PROFILE): the command is for managed instances only` ;
    - `LIBREFOLIO_ADMIN_EMAIL` non définie : `LIBREFOLIO_ADMIN_EMAIL is not set: it holds the address the owner must have` ;
    - un nom d’utilisateur inconnu : `User '<username>' not found` ;
    - un autre compte qui possède déjà cette adresse, ou qui l’a comme nom d’utilisateur : `Another account already has the address of LIBREFOLIO_ADMIN_EMAIL, or has it as its username: free it first with user set-email`. Libérez-la d’abord avec [`user set-email`](set_email.md#set-email).
