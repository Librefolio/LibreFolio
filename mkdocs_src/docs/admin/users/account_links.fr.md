# 📋 Liens de compte {: #account-links }

Tous les liens à usage unique de l'instance, et leur état : invitations, liens de réinitialisation du mot de passe, vérifications d'e-mail, lien de configuration du premier administrateur, changement d'e-mail du propriétaire d'une instance gérée, et les changements d'adresse que les utilisateurs ont demandés depuis leur Profil. Le lien lui-même n'apparaît jamais ici : il n'est affiché qu'une seule fois, au moment de sa création.

**Où :** **Utilisateurs**, la section **Liens de compte**, sous les comptes.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users" alt="La section Liens de compte, sous les comptes"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 📖 Lire le tableau {: #read-account-links }

| Colonne | Ce qu'elle affiche |
|---|---|
| **Type** | *Invitation*, *Réinitialisation du mot de passe*, *Vérification de l'e-mail*, *Configuration de l'administrateur* ou *Changement d'e-mail* |
| **Pour** | Le compte sur lequel le lien agit ; pour une invitation, l'adresse qui y est inscrite, ou *Quiconque possède le lien* ; un badge **Admin** lorsque l'invitation crée un administrateur |
| **Créé par** | L'administrateur qui l'a créé ; *—* lorsque LibreFolio ou la personne l'a demandé (une vérification, une réinitialisation depuis la page de connexion) |
| **Créé**, **Expire** | Date et heure |
| **État** | *Ouvert* ; *Utilisé*, avec quand et par qui ; *Expiré* ; *Révoqué*, avec quand |

Les liens ouverts figurent dans le premier tableau. Les liens clos — utilisés, expirés ou révoqués — se trouvent dans la section **Liens clos**, repliée : cliquez dessus pour l'ouvrir. Chaque tableau trie, filtre, masque des colonnes et pagine les longues listes, comme tous les tableaux de l'application.

---

## 🚫 Révoquer un lien {: #revoke-link }

1. Ouvrez le menu (⋮) d'un lien ouvert et choisissez **Révoquer**.
2. Confirmez.

Le lien cesse immédiatement de fonctionner, et une invitation libère sa place.

- ✅ Révocables ici : les invitations, les liens de réinitialisation du mot de passe, les vérifications d'e-mail et
  les changements d'adresse qu'un utilisateur a demandés depuis son Profil. Révoquer le dernier d'un changement
  d'adresse annule la demande : le compte conserve son adresse.
- 👑 Le lien de configuration de l'administrateur en attente est annulé depuis son compte :
  [Annuler son lien de configuration](waiting.md#cancel-setup).
- 🗝️ Le changement d'e-mail du propriétaire d'une instance gérée suit l'adresse définie par l'hôte : il n'est pas révoqué ici.
