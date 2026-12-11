# 👥 Utilisateurs et invitations {: #users-and-invitations }

Un administrateur gère les comptes de l'instance — qui peut se connecter, qui est administrateur, qui est
invité — dans un seul onglet : **Paramètres › Administration › Utilisateurs**. Il en va de même sur chaque installation.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users" alt="L'onglet Utilisateurs : places, comptes et liens de compte"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧭 Ouvrir l'onglet {: #open-the-tab }

1. Ouvrez **Paramètres** (icône d'engrenage dans la barre latérale), puis **Administration**, puis l'onglet **Utilisateurs**, à côté de
   **Paramètres globaux**.

    Seuls les administrateurs voient cet onglet.

L'onglet se lit de haut en bas : les places occupées et qui peut s'inscrire, les comptes, les liens à usage unique. Après
chaque modification, il recharge ses listes : il affiche toujours ce que contient le serveur.

---

## 📚 Ce que vous faites ici

| Page | Contenu |
|---|---|
| 📏 **[Places et inscriptions](places.md)** | Le décompte en haut, la limite d'utilisateurs et qui peut s'inscrire |
| 👤 **[Comptes](accounts.md)** | Les badges d'une ligne, ce que fait chaque action et pourquoi une action est désactivée |
| ⏳ **[Comptes en attente](waiting.md)** | Un compte en attente de son e-mail, ou l'administrateur initial en attente de son lien de configuration |
| ✉️ **[Invitations](invitations.md)** | Un lien qui permet à quelqu'un de créer un compte |
| 🔑 **[Liens de réinitialisation de mot de passe](reset_links.md)** | Un lien pour choisir un nouveau mot de passe |
| 🌐 **[Partager un lien](share_link.md)** | L'adresse serveur d'un lien et son envoi par e-mail |
| 📋 **[Liens de compte](account_links.md)** | Tous les liens à usage unique et leur état ; révoquer un lien |
| 🗑️ **[Supprimer un compte](delete.md)** | Ce qu'une suppression emporte avec elle |
| 💻 **[En ligne de commande](command_line/index.md)** | Les mêmes tâches sur un serveur sans navigateur, et quelques autres |

!!! tip "💻 Sur un serveur sans navigateur"

    La ligne de commande effectue la plupart de ces opérations, et va même au-delà de la limite d'utilisateurs. Elle ne peut ni supprimer un compte ni
    révoquer une invitation : [En ligne de commande](command_line/index.md).

---

## 🔗 Voir aussi {: #related }

- 📝 **[Variables d'environnement](../configuration_accounts/sign_ups.md#accounts)** — « Comptes et inscriptions » : `LIBREFOLIO_MAX_USERS`, `LIBREFOLIO_REGISTRATION` et `LIBREFOLIO_PUBLIC_URL`
- ⚙️ **[Paramètres globaux](../settings/index.md)** — « Qui peut s'inscrire » : le paramètre **Inscription**
- 👤 **[Profil](../../user/settings/profile/index.md)** — Votre propre compte et comment le supprimer
- 🧑‍💻 Pour les développeurs : **[API administrateur](../../developer/architecture/access_control/admin_api.md#admin-user-api)** et **[Composants des paramètres](../../developer/frontend/components/features/settings/users.md#userstab)**
