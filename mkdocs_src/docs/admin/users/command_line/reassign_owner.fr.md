# 🗝️ Rendre une instance gérée à son propriétaire {: #reassign-owner }

```bash
pipenv run ./dev.py user reassign-owner <username>
```

Pour une instance `managed` dont l’adresse du propriétaire a été confirmée par erreur, ou qui a été reprise : le compte `<username>` devient le propriétaire, avec l’adresse de `LIBREFOLIO_ADMIN_EMAIL`. C’est le même traitement qu’une restauration applique au compte du propriétaire quand elle en ferme le mot de passe.

- 👑 Le compte prend l’adresse de `LIBREFOLIO_ADMIN_EMAIL`, devient un administrateur actif et l’unique propriétaire : la marque de propriétaire de tout autre compte est effacée.
- 🔑 Son mot de passe cesse de fonctionner et ses sessions se terminent ; tous les liens du compte sont annulés, y compris les [liens de réinitialisation](reset_link.md#reset-link).
- 🪪 Ses associations avec le [fournisseur de connexion](../../configuration_accounts/sso.md#sso) sont supprimées : qui entrait par là reste dehors. Le propriétaire peut associer de nouveau son propre utilisateur depuis le Profil.
- 📧 Un lien de réinitialisation de mot de passe est envoyé par e-mail à cette adresse : le propriétaire l’ouvre et choisit un mot de passe. La commande n’affiche jamais le lien.

  Si l’e-mail ne peut pas être envoyé, l’avertissement dans le terminal dit pourquoi, sans le lien : réparez l’e-mail, puis envoyez un nouveau lien avec [`user owner-link`](owner_link.md#owner-link).
- 🔓 Lorsqu’une restauration n’a pas pu donner de compte au propriétaire, la commande règle aussi cela : LibreFolio sert de nouveau dès que vous le redémarrez.
- ❌ Refusé, avec le code de sortie `1` et sans rien modifier :
    - une instance qui n’est pas `managed` : `This instance is not managed (LIBREFOLIO_PROFILE): the command is for managed instances only` ;
    - `LIBREFOLIO_ADMIN_EMAIL` non définie : `LIBREFOLIO_ADMIN_EMAIL is not set: it holds the address the owner must have` ;
    - un nom d’utilisateur inconnu : `User '<username>' not found` ;
    - un autre compte qui possède déjà cette adresse, ou qui l’a comme nom d’utilisateur : `Another account already has the address of LIBREFOLIO_ADMIN_EMAIL, or has it as its username: free it first with user set-email`. Libérez-la d’abord avec [`user set-email`](set_email.md#set-email).
    - le propriétaire est en train d’être défini, par un démarrage ou par une autre commande (`restore_in_use`) : relancez la commande.
    - une autre restauration, confirmée par-dessus celle qui attend son propriétaire, n’est pas terminée (`restore_already_pending` ; `restore_in_use` lorsqu’un démarrage s’est interrompu à mi-chemin) : faites ce que dit la commande, puis relancez-la.
