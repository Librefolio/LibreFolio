# 🔑 Liens de réinitialisation du mot de passe {: #reset-links }

Lorsque quelqu'un a oublié son mot de passe, envoyez-lui un lien pour en choisir un nouveau lui-même. Avec l'e-mail, il peut aussi en demander un depuis la page de connexion : [Mots de passe oubliés](../email_flows/forgot_password.md#forgot-password).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-reset-link" alt="La fenêtre du lien de réinitialisation du mot de passe, avec le lien prêt à copier"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ➕ Créer un lien de réinitialisation {: #create-reset-link }

**Où :** la ligne du compte, bouton **Lien de réinitialisation du mot de passe**. Sur le serveur : `pipenv run ./dev.py user reset-link <username>` ([ligne de commande](command_line/index.md)).

1. Ouvrez la ligne et cliquez sur **Lien de réinitialisation du mot de passe**.

    La boîte de dialogue explique : *Un lien à usage unique pour définir un nouveau mot de passe, valable 30 minutes. Les liens créés auparavant pour ce compte cessent de fonctionner.*

2. Cliquez sur **Créer le lien**.

3. Vérifiez l'[adresse du serveur](share_link.md#server-address), cliquez sur **Copier** et envoyez le lien, ou cliquez sur **Envoyer par e-mail** ([Envoyer par e-mail](share_link.md#send-by-email)). Puis **Terminé**.

    La personne ouvre le lien et choisit le mot de passe : [Premiers pas](../../user/getting-started/index.md).

---

## 📌 Bon à savoir {: #reset-link-rules }

- ⏱️ Le lien fonctionne une fois, pendant 30 minutes ; seul le lien le plus récent d'un compte est valide.
- 🔒 Il cesse également de fonctionner dès que la personne change son mot de passe ou son adresse e-mail, ou lorsque vous exécutez `user reset` ou `user set-email` sur la [ligne de commande](command_line/index.md).
- 🚪 La création du lien ne déconnecte personne. Lorsque la personne définit le nouveau mot de passe, le compte est déconnecté de tous les appareils.
- 🔗 Le lien n'est affiché qu'une seule fois : s'il est perdu, créez-en un nouveau.
