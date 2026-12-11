# 👥 Utilisateurs et invitations

Un administrateur gère les comptes de l'instance — qui peut se connecter, qui est administrateur, qui est invité — dans un seul onglet.

**Où :** **Paramètres › Administration › Utilisateurs**. Identique sur chaque installation.

---

## 🧭 Ouvrir l'onglet {: #open-the-tab }

1. Ouvrez **Paramètres** (icône d'engrenage dans la barre latérale), puis **Administration**, puis l'onglet **Utilisateurs**, à côté de **Paramètres globaux**.

    Seuls les administrateurs voient cet onglet.

L'onglet comporte trois parties : les **places** occupées, en haut ; les **Comptes** ; les **Liens de compte**. Après chaque modification, il recharge ses listes : il affiche toujours ce que le serveur détient.

!!! tip "💻 Sur un serveur sans navigateur"

    La [ligne de commande](../cli_tools/index.md) effectue la plupart de ces tâches, sur le serveur, dans le dossier de LibreFolio :

    ```bash
    pipenv run ./dev.py user invite
    pipenv run ./dev.py user reset-link <username>
    pipenv run ./dev.py user deactivate <username>
    pipenv run ./dev.py user activate <username>
    pipenv run ./dev.py user promote <username>
    pipenv run ./dev.py user demote <username>
    pipenv run ./dev.py user reset-onboarding <username>
    ```

    Avec Docker, la commande s'exécute dans le conteneur : « Où exécuter les commandes » dans [Outils en ligne de commande](../cli_tools/index.md).
    La ligne de commande va aussi au-delà de la limite d'utilisateurs. Elle ne peut pas supprimer un compte ni révoquer une invitation.

---

## 🔗 Voir aussi {: #related }

- 📝 **[Variables d'environnement](../configuration_accounts/sign_ups.md#accounts)** — « Comptes et inscriptions » : `LIBREFOLIO_MAX_USERS`, `LIBREFOLIO_REGISTRATION` et `LIBREFOLIO_PUBLIC_URL`
- ⚙️ **[Paramètres globaux](../settings/index.md)** — « Qui peut s'inscrire » : le paramètre **Inscription**
- 🛠️ **[Outils en ligne de commande](../cli_tools/index.md)** — « Gérer les utilisateurs » : la plupart de ces tâches, sans navigateur
- 👤 **[Profil](../../user/settings/profile/index.md)** — Votre propre compte et comment le supprimer
- 🧑‍💻 Pour les développeurs : **[API administrateur](../../developer/architecture/access_control/admin_api.md#admin-user-api)** et **[Composants des paramètres](../../developer/frontend/components/features/settings/users.md#userstab)**
