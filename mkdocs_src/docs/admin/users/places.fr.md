# 📏 Places et inscriptions {: #places }

En haut de l'onglet **Utilisateurs**, un compteur indique combien de places sont occupées et un sélecteur indique qui peut s'inscrire.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users" alt="L'onglet Utilisateurs : places, comptes et liens de compte"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔢 Les places occupées {: #places-count }

L'en-tête compte les places occupées : **3 / 10 comptes** avec une limite d'utilisateurs, **3 comptes** sans.

| Prend une place | |
|---|---|
| Compte actif | ✅ |
| Invitation ouverte | ✅ |
| Compte [en attente de son e-mail](waiting.md#waiting) | ✅ tant que son lien est actif |
| Administrateur initial [en attente de son lien de configuration](waiting.md#pending-setup) | ✅ |
| Compte désactivé | ❌ |

**Où la limite est définie :** dans le fichier `.env` de LibreFolio, avec `LIBREFOLIO_MAX_USERS` : [Quand l'instance est pleine](../configuration_accounts/user_limit.md#user-limit).

---

## 🚫 Lorsque Inviter est désactivé {: #invite-off }

| Raison | Ce que dit l'onglet | Ce que vous pouvez faire |
|---|---|---|
| 🚫 L'instance est pleine | Une bannière : *L'instance est pleine : aucune nouvelle invitation tant que vous n'avez pas désactivé ou supprimé un compte, ni révoqué une invitation.* Même un compte désactivé ne peut pas être réactivé, sauf s'il est [en attente de son e-mail](waiting.md#waiting) avec un lien actif | Désactiver ou supprimer un compte, ou révoquer une invitation |
| 🔒 Le paramètre global **Inscription** est **Fermée** | Il vous indique de le modifier dans [Paramètres globaux](../settings/index.md), « Qui peut s'inscrire » | Le modifier là-bas, ou dans [Qui peut s'inscrire](#registration) ci-dessous |
| 🔒 Le serveur ferme l'inscription avec `LIBREFOLIO_REGISTRATION` | Il nomme la variable | Seule la configuration du serveur peut la rouvrir |

---

## 🚪 Qui peut s'inscrire {: #registration }

**Où :** le sélecteur **Qui peut s'inscrire**, à côté de **Inviter**. C'est le paramètre global **Inscription**, le même que dans [Paramètres globaux](../settings/index.md) (« Qui peut s'inscrire »).

1. Choisissez **Ouverte**, **Sur invitation** ou **Fermée**.

    Le choix est enregistré immédiatement, sans bouton **Enregistrer**, et l'onglet relit le paramètre.

- ⚠️ Seule **Ouverte** vous demande de confirmer d'abord : elle laisse entrer quiconque atteint la page de connexion. Si vous annulez, le mode reste tel qu'il était.
- 🔒 Si le serveur définit le mode avec `LIBREFOLIO_REGISTRATION`, le sélecteur est désactivé et l'onglet nomme la variable.
