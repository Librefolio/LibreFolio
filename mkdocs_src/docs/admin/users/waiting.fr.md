# ⏳ Comptes en attente

Deux sortes de comptes attendent avant de pouvoir se connecter : un nouveau compte qui attend la vérification de son e-mail, et l'administrateur initial qui attend son lien de configuration. Les deux affichent un badge au lieu de **Désactivé**, et les deux détiennent déjà leur place.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-waiting" alt="L'onglet Utilisateurs avec un compte en attente de son e-mail et l'administrateur initial en attente de son lien de configuration, chacun avec son badge"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ⏳ Comptes en attente de leur e-mail {: #waiting }

Avec **Exiger la vérification de l'e-mail** activé ([Paramètres globaux](../settings/index.md)), un nouveau compte attend que son propriétaire confirme l'adresse avec le lien que LibreFolio lui envoie par e-mail. Jusque-là :

- 🏷️ la ligne affiche **En attente de vérification** au lieu de **Désactivé**, même après l'expiration du lien. Survolez l'icône d'information à côté du badge, ou cliquez dessus, pour l'indice : *Son propriétaire n'a pas encore ouvert le lien de vérification : en se connectant, il peut s'en faire envoyer un nouveau. Réactiver le laisse entrer tout de suite, sans l'e-mail* ;
- 📏 il prend une place tant que son lien est actif, soit pendant les 24 heures suivant l'envoi du dernier lien ;
- ✅ **Réactiver** le laisse entrer immédiatement : il peut se connecter, et les liens déjà envoyés cessent de fonctionner.

  Tant que le lien est actif, aucune place libre n'est nécessaire (la sienne est déjà comptée) : cela fonctionne même sur une instance pleine, comme le fait `user activate` sur la [ligne de commande](command_line/index.md), sans avertissement de limite. Si le lien a expiré, une place libre est nécessaire, comme pour tout compte désactivé ;
- 🗑️ **Supprimer** le supprime, comme tout compte ;
- ⛔ l'onglet n'offre pas de **Désactiver** pour un compte qui n'est pas actif. Sur le serveur, `user deactivate` le conserve mais met fin à l'attente : ses liens cessent de fonctionner, sa place est libérée, la ligne affiche de nouveau **Désactivé**, et il ne peut se connecter qu'une fois réactivé.

Fonctionnement de la vérification et ses limites : [Vérification de l'e-mail](../email_flows/verification.md#verification).

---

## 👑 En attente de son lien de configuration {: #pending-setup }

Lorsque LibreFolio crée l'administrateur de `LIBREFOLIO_ADMIN_EMAIL` au premier démarrage, le compte attend, inactif, que quelqu'un ouvre son lien de configuration et choisisse le mot de passe, ou le configure d'une autre manière (ci-dessous) : [L'administrateur initial](../configuration_accounts/initial_admin.md#initial-admin). Jusque-là :

- 🏷️ la ligne affiche **En attente de configuration** au lieu de **Désactivé**, même après l'expiration du lien ou son [annulation](#cancel-setup) ;
- 📏 il prend une place, comme un compte actif ;
- ⛔ le panneau n'a pas de **Réactiver** : personne ne connaît son mot de passe, et l'activer empêcherait aussi le lien de configuration de fonctionner. À sa place se trouve **Annuler le lien de configuration** ([ci-dessous](#cancel-setup)), avec sa raison, comme dans [Lorsqu'une action est désactivée](accounts.md#action-off) ;
- 🔒 **Retirer administrateur** est désactivé, avec sa raison ([Lorsqu'une action est désactivée](accounts.md#action-off)). Pour arrêter le lien déjà remis, annulez-le ; pour arrêter complètement le compte, supprimez-le ;
- 🗑️ **Supprimer** ne nécessite pas de **Retirer administrateur** au préalable, contrairement à tout autre administrateur ;
- les autres actions sont celles de tout compte désactivé.

Le serveur refuse de l'activer ou de le rétrograder. Si une telle modification atteint quand même le serveur, par exemple depuis une liste chargée auparavant, l'onglet indique *Cet administrateur attend sa configuration : il ne peut être ni réactivé ni rétrogradé ici.* et rien ne change ([API administrateur](../../developer/architecture/access_control/admin_api.md#admin-user-api), pour les développeurs).

Les issues de l'attente :

```mermaid
flowchart LR
    W["⏳ En attente de configuration<br>occupe une place"] -- "lien de configuration utilisé,<br>ou user activate" --> A["✅ Actif"]
    W -- "user reset,<br>ou lien de réinitialisation utilisé" --> D["Désactivé<br>aucune place occupée"]
    D -- "Réactiver<br>nécessite une place libre" --> A
    W -- "Annuler le lien de configuration :<br>toujours en attente" --> W
    W -- Supprimer --> X["🗑️ Supprimé"]
```

Seul le lien de configuration fait entrer l'administrateur directement. `user activate` rend le compte actif, mais avec un mot de passe que personne ne connaît tant que `user reset` ou un lien de réinitialisation ne lui en donne pas un. Un mot de passe défini de toute autre manière laisse un compte désactivé, qui a besoin d'une place libre pour revenir.

### 🔁 Un nouveau lien de configuration {: #new-setup-link }

L'onglet n'a pas de bouton pour en créer un. **Où :** sur le serveur, dans le dossier de LibreFolio :

```bash
pipenv run ./dev.py user setup-link
```

La commande affiche le lien : [Un nouveau lien de configuration pour l'administrateur initial](command_line/setup_link.md#setup-link). Une fois utilisé, le compte est actif comme tout autre.

### 🛠️ Configurer d'une autre manière {: #setup-another-way }

Le compte cesse aussi d'attendre sans son lien :

| Où | Comment | Résultat |
|---|---|---|
| Sur le serveur | `user activate` | La ligne de commande ne le refuse pas, contrairement à l'onglet, et n'affiche aucun avertissement de limite : le compte détient déjà sa place. Son mot de passe reste celui que personne ne connaît, jusqu'à ce que `user reset` ou un lien de réinitialisation lui en donne un |
| Sur le serveur | `user reset` | Un mot de passe est attribué. Le compte reste inactif jusqu'à son activation |
| Dans son panneau, ou sur le serveur | Un [lien de réinitialisation du mot de passe](reset_links.md#reset-links) utilisé : depuis **Lien de réinitialisation du mot de passe**, ou affiché par `user reset-link` | Comme ci-dessus : inactif jusqu'à son activation |

Dès lors, tout lien de configuration cesse de fonctionner : la page de configuration indique *Ce lien a été retiré.*, et `user setup-link` ne trouve aucun administrateur en attente.

L'onglet l'affiche comme tout autre compte : **Désactivé** jusqu'à ce qu'il soit actif, avec **Réactiver**. Il ne prend plus de place, donc **Réactiver** nécessite une place libre. Un lien de réinitialisation que personne n'utilise le laisse en attente, comme le fait l'[annulation de son lien de configuration](#cancel-setup).

---

## 🚫 Annuler son lien de configuration {: #cancel-setup }

Lorsque le lien est allé à la mauvaise personne, ou que quelqu'un d'autre a pu le voir (un e-mail transféré, le journal du serveur).

**Où :** la ligne du compte **En attente de configuration**, bouton **Annuler le lien de configuration**. Sur le serveur, `user deactivate` sur ce compte annule le lien de la même manière.

1. Ouvrez la ligne et cliquez sur **Annuler le lien de configuration**.

    La boîte de dialogue demande *Annuler le lien de configuration de {username} ?* et explique : *Le lien déjà remis cesse de fonctionner. Le compte continue d'attendre sa configuration : un nouveau lien provient de « dev.py user setup-link » sur le serveur, ou de votre hébergeur.*

2. Cliquez sur **Annuler le lien**.

    Un message confirme : *Le lien de configuration de {username} ne fonctionne plus.*

Ce qui se passe :

- 🔗 tous les liens de configuration du compte cessent de fonctionner, y compris celui déjà remis : quiconque l'ouvre lit *Ce lien a été retiré.* et ne peut pas configurer le compte ;
- ⏳ le compte continue d'attendre : la ligne affiche toujours **En attente de configuration**, il conserve sa place, et il ne peut pas être réactivé ici ;
- 🔁 pour laisser entrer l'administrateur, donnez un nouveau lien avec `user setup-link` sur le serveur (ci-dessus). Redémarrer le serveur avec le même `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` ne donne aucun nouveau lien : l'instance a déjà vu ce jeton.

  Chaque démarrage consigne un avertissement indiquant que le lien de configuration a été retiré, et demande d'exécuter `dev.py user setup-link` ou de définir un nouveau jeton.

??? info "Cas particuliers"

    | Cas | Ce qui se passe |
    |---|---|
    | L'administrateur a terminé sa configuration après le chargement de votre liste | Rien à annuler : LibreFolio ne change rien et indique *Cet administrateur a terminé sa configuration entre-temps : rien n'a été modifié.* L'onglet se recharge : la ligne affiche un administrateur actif, avec **Désactiver** à la place de **Annuler le lien de configuration** ; son propriétaire s'est connecté |
    | Vous voulez supprimer le compte | **Supprimer** ([Supprimer un compte](delete.md#delete)), sans **Retirer administrateur** au préalable. Le compte est supprimé avec ses liens de configuration, la place est libérée et plus personne n'attend de configuration : `user setup-link` ne trouve personne, et les variables `LIBREFOLIO_ADMIN_*` ne créent rien aux démarrages suivants, puisque l'instance possède des comptes |
    | Vous voulez le supprimer, mais la configuration a été terminée entre-temps | Rien n'est supprimé : la boîte de dialogue indique *Un administrateur doit être rétrogradé avant de pouvoir être supprimé.*, car il est désormais un administrateur actif |
