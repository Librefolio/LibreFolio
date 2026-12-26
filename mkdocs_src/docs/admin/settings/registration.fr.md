# 🚪 Qui peut s'inscrire {: #registration }

**Où :** **Paramètres globaux › Sécurité › Inscription**, ou l'onglet [Utilisateurs](../users/places.md#registration), à côté de **Inviter** : là, le mode est enregistré immédiatement, seul le mode **Ouverte** demande d'abord une confirmation.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-registration" alt="Le haut de l'onglet Utilisateurs, avec le sélecteur Inscription ouvert sur ses trois modes"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Mode | Qui peut créer un compte |
|---|---|
| 🌐 **Ouverte** | Quiconque atteint la page de connexion, avec **S'inscrire ici**. |
| ✉️ **Sur invitation** (par défaut) | Uniquement les personnes disposant d'un lien d'invitation. Créez un lien par personne depuis l'onglet [Utilisateurs](../users/invitations.md#invitations) ou depuis la [ligne de commande](../users/command_line/invite.md#invite), et envoyez-le. La page de connexion n'affiche pas **S'inscrire ici**. |
| 🔒 **Fermée** | Personne, pas même avec un lien d'invitation. La page de connexion n'affiche pas **S'inscrire ici**. |

- 👑 Le premier compte d'une nouvelle instance peut toujours être créé, quel que soit le mode : voir l'avertissement ci-dessous.
- 🆕 Une nouvelle instance démarre en **Sur invitation**.
- ✉️ Un lien d'invitation ne fonctionne qu'une fois, pendant 7 jours, et peut conférer au nouveau compte le rôle d'administrateur. Avec **Ouverte**, personne n'en a besoin, mais un lien confère tout de même son rôle.
- 💻 Quel que soit le mode, la [ligne de commande](../cli_tools/index.md) peut créer des comptes avec `user create`.
- 📏 Avec une limite d'utilisateurs, personne ne peut s'inscrire sans invitation une fois l'instance pleine : [Quand l'instance est pleine](../configuration_accounts/user_limit.md#user-limit).
- 🪪 Avec un [fournisseur de connexion](../configuration_accounts/sso.md#sso), le mode vaut aussi pour ses utilisateurs, et le premier compte d'une nouvelle instance peut en venir. **Ouverte** laisse entrer quiconque a un compte chez le fournisseur : avec un fournisseur public, tout le monde ([Qui entre depuis le fournisseur](../configuration_accounts/sso_people.md#first-sign-in)).
- 🔒 **Dans le fichier `.env`**, `LIBREFOLIO_REGISTRATION` fixe le mode : le champ l'affiche aux deux endroits, ne peut pas être modifié et indique *Défini sur le serveur par LIBREFOLIO_REGISTRATION : modifiez-le à cet endroit*. **Tout réinitialiser par défaut** le laisse intact. Voir [Comptes et inscriptions](../configuration_accounts/sign_ups.md#accounts).

??? info "Données d'une version précédente"

    Une instance mise à jour depuis une version antérieure conserve le mode qu'elle avait, et son interrupteur **Activer l'inscription** devient **Ouverte** s'il était activé, **Fermée** s'il était désactivé. Une instance **Ouverte** le reste jusqu'à ce que vous la changiez (**Réinitialiser par défaut** propose **Sur invitation**) : une fois que tout le monde a un compte, choisissez **Sur invitation** ou **Fermée**.

!!! warning "🆕 Une nouvelle instance : créez d'abord votre compte"

    Tant que le premier compte n'existe pas, quiconque atteint la page de connexion peut le créer avec **S'inscrire ici**, quel que soit le mode, `LIBREFOLIO_REGISTRATION` compris, et ce compte devient l'administrateur.

    Inscrivez-vous dès que le serveur est démarré, avant de le rendre joignable depuis internet. À partir du deuxième compte, le mode s'applique : avec **Sur invitation**, la valeur par défaut, la page de connexion n'affiche plus **S'inscrire ici**.

    Ou créez le premier administrateur **dans le terminal du serveur**, sans navigateur ([ligne de commande](../cli_tools/index.md)) :

    ```bash
    pipenv run ./dev.py user create <username> <email> <password>
    ```

    Avec Docker : `docker compose exec librefolio python dev.py user create <username> <email> <password>`.

    Ou définissez `LIBREFOLIO_ADMIN_EMAIL` **dans le fichier `.env`** avant le premier démarrage : LibreFolio crée lui-même l'administrateur, avec un lien de configuration pour vous, et personne ne peut s'inscrire à sa place ([L'administrateur initial](../configuration_accounts/initial_admin.md#initial-admin)).

---

## 📢 L'avertissement d'inscription ouverte {: #open-registration-warning }

Tant que l'**Inscription** est **Ouverte**, un administrateur qui ouvre LibreFolio à une adresse hors du réseau local lit, au-dessus des pages de l'application :

*L'inscription est ouverte et cette instance est joignable depuis l'extérieur de votre réseau local : quiconque la trouve peut créer un compte.*

Son lien, **Changer qui peut s'inscrire**, ouvre **Paramètres › Administration › Paramètres globaux**. Lorsque `LIBREFOLIO_REGISTRATION` fixe le mode, l'avertissement nomme cette variable à la place et n'a pas de lien : seule la configuration du serveur (fichier `.env`) peut le changer ([Comptes et inscriptions](../configuration_accounts/sign_ups.md#accounts)).

- 👑 Seuls les administrateurs le voient.
- 🌐 Votre navigateur en décide, d'après le nom ou l'adresse IP de la barre d'adresse (le port n'a pas d'importance). Rien n'est envoyé au serveur et rien ne teste si l'instance est réellement joignable depuis internet. Ce qui suit compte comme local, sans avertissement :
    - `localhost` et tout nom se terminant par `.localhost` ;
    - un nom sans point, comme `nas`, et tout nom se terminant par `.local`, `.lan`, `.home.arpa` ou `.internal` ;
    - les adresses IPv4 de `127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` et `100.64.0.0/10` (NAT de niveau opérateur, la plage dans laquelle Tailscale numérote ses appareils) ;
    - l'adresse IPv6 `::1` et celles de `fc00::/7` et `fe80::/10` ; une adresse IPv4 écrite en IPv6, comme `::ffff:192.168.1.10`, compte comme l'adresse IPv4 qu'elle transporte.

    Les majuscules et un point final ne changent rien. Toute autre adresse compte comme extérieure, y compris les noms Tailscale se terminant par `.ts.net` : Tailscale Funnel peut les publier sur internet.
- ✖️ Le bouton de fermeture le masque jusqu'au prochain chargement de la page.
- 🔄 Il disparaît dès que le mode n'est plus **Ouverte** : enregistrer l'**Inscription** le met à jour immédiatement.
- 🛡️ L'onglet [Sécurité](security_tab.md#security-tab) liste le même avertissement parmi ses constats tant qu'il est valable, même après que vous l'avez fermé.

Comment il décide, pour les développeurs : [L'avertissement d'inscription ouverte](../../developer/architecture/security/endpoints.md#open-registration-warning).
