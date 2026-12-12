# ✉️ Invitations {: #invitations }

Une invitation est un lien qui permet à une personne de créer son propre compte, avec le nom d'utilisateur, l'e-mail et le mot de passe qu'elle choisit. Vous le créez, et vous le remettez.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-invite-link" alt="Un lien d'invitation qui vient d'être créé"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ➕ Inviter quelqu'un {: #invite-someone }

**Où :** **Utilisateurs**, bouton **Inviter**. Sur le serveur : `pipenv run ./dev.py user invite` ([ligne de commande](command_line/index.md)).

1. Cliquez sur **Inviter**.

2. Facultatif : saisissez leur adresse dans **E-mail (facultatif)**.

    Ce n'est qu'une indication de la personne à qui l'invitation est destinée : le lien fonctionne pour quiconque l'ouvre. La liste des invitations l'affiche, et le formulaire d'inscription en part, modifiable.

3. Cochez **Administrateur** si le nouveau compte doit gérer l'instance.

4. Cliquez sur **Créer le lien**.

    *Partagez ce lien : il fonctionne une fois, pendant 7 jours.* Vérifiez l'[adresse du serveur](share_link.md#server-address), cliquez sur **Copier** et envoyez le lien vous-même (message ou e-mail), ou laissez LibreFolio l'envoyer : [Envoyer par e-mail](share_link.md#send-by-email).

5. Cliquez sur **Terminé**.

    L'invitation apparaît dans [Liens de compte](account_links.md#account-links). La personne ouvre le lien et crée le compte avec le nom d'utilisateur, l'e-mail et le mot de passe qu'elle choisit : [Premiers pas](../../user/getting-started/index.md) montre ce qu'elle voit.

---

## 📌 Bon à savoir {: #invitation-rules }

- 🔗 Le lien n'est affiché qu'une seule fois, au moment où vous le créez. S'il est perdu, révoquez l'invitation et créez-en une nouvelle.
- 📏 Une invitation prend une place dès sa création jusqu'à son utilisation, sa révocation ou son expiration ; le compte qu'elle crée prend ensuite cette place.
- 🔤 Une adresse e-mail n'appartient qu'à un seul compte, quelles que soient les majuscules (`Anna@example.com` est `anna@example.com`), mais seules les lettres A à Z sont comparées de cette façon : `Émile@example.com` et `émile@example.com` sont deux adresses différentes.
