# ⚙️ Paramètres globaux

Les paramètres globaux s'appliquent à toute l'instance et à chaque utilisateur. Ils résident dans la base de données.

Seuls les administrateurs disposent de l'onglet pour les voir et les modifier. Ils ne sont pas secrets : l'application les lit pour chaque utilisateur connecté (la limite de téléversement, les valeurs par défaut des [Préférences](../../user/settings/preferences.md)…) et tout utilisateur connecté peut les lire via l'API.

Certains ont une variable dans le fichier `.env` qui les fixe ou qui prime : chaque paramètre l'indique dans [Ce que fait chaque paramètre](what_each_setting.md).

---

## ✏️ Modifier un paramètre {: #change }

Déverrouillez l'onglet, modifiez, enregistrez.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="global-settings" alt="Paramètres globaux, onglet verrouillé : les catégories à gauche, chaque paramètre avec sa valeur, puis l'état du planificateur, sa planification et les caches du serveur"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Modifier un paramètre](change.md)

## 📋 Ce que fait chaque paramètre {: #what-each-setting }

Chaque paramètre, sa valeur par défaut et quand le changer.

➡️ [Ce que fait chaque paramètre](what_each_setting.md)

## 🚪 Qui peut s'inscrire {: #who-can-sign-up }

**Ouvert**, **Sur invitation** ou **Fermé**, et l'avertissement d'une instance ouverte.

➡️ [Qui peut s'inscrire](registration.md)

## 🕐 Planificateur de données de marché {: #scheduler }

Les mises à jour automatiques des prix, des taux et des profils, leur planification et leur journal.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="scheduler-config" alt="La boîte de dialogue Configuration de la planification : l'horloge UTC du serveur, le fuseau horaire, l'intervalle d'actualisation, les heures et les jours de synchronisation, et l'horizon de lookback"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Planificateur de données de marché](scheduler.md)

## ⏸️ Pauses des fournisseurs {: #about-provider-pauses }

Ce qui se passe quand un fournisseur répond « trop de requêtes ».

➡️ [Pauses des fournisseurs](provider_pauses.md)

## 🗄️ Caches du serveur {: #about-server-caches }

Les réponses des fournisseurs et les résultats gardés en mémoire, et comment les vider.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="cache-panel" alt="Le panneau État du cache : chaque cache avec sa taille par rapport à son maximum, sa durée de vie et un bouton Vider, sous Actualiser et Tout vider"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Caches du serveur](server_caches.md)

## 🛡️ Sécurité {: #security }

Les contrôles de la configuration de l'instance.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="security" alt="L'onglet Sécurité : les constats, puis les contrôles réussis"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Sécurité](security_tab.md)

---

## 🗂️ Paramètres › Administration {: #administration }

**Où :** **Paramètres** (icône d'engrenage dans la barre latérale) › **Administration**, à l'extrémité droite de la barre d'onglets sur un écran large. Seuls les administrateurs ont ce groupe.
Cliquez sur **Administration** : cela ouvre **Paramètres globaux** et une seconde rangée d'onglets sous la première.

| Onglet | À quoi il sert |
|---|---|
| ⚙️ **Paramètres globaux** | Les paramètres de cette page |
| 👥 **Utilisateurs** | Les comptes, les invitations et les liens de réinitialisation du mot de passe : [Utilisateurs et invitations](../users/index.md) |
| 💾 **Sauvegarde** | Toute l'instance dans une archive, et sa restauration : [Sauvegarde, restauration et déplacement](../backup_restore/index.md) ; pour en créer une depuis l'application, commencez par le [démarrage rapide](../backup_restore/index.md#quick-start) |
| ✉️ **Email** | Si LibreFolio peut envoyer des emails, et un email de test : [Email](../email/index.md) |
| 🛡️ **Sécurité** | Comment l'instance est configurée et ce qui demande votre attention : [Sécurité](security_tab.md#security-tab) |

- 👤 Un utilisateur qui n'est pas administrateur n'a ni ce groupe ni ses onglets : ses **Paramètres** se terminent par **À propos**, et un lien vers un onglet du groupe ouvre son **Profil**.
- 🔁 Cliquez sur **Administration** alors qu'un de ses onglets est ouvert : cet onglet reste ouvert.
- 🔗 Chaque onglet a sa propre adresse, pour un signet ou un lien : `/settings/admin/global`, `/settings/admin/users`, `/settings/admin/backup`, `/settings/admin/email`, `/settings/admin/security` ; `/settings/admin` ouvre le premier onglet du groupe. L'adresse suit l'onglet ouvert, et **Retour** revient au précédent.
- 🔢 Un nombre sur **Sécurité**, répété sur **Administration**, compte les erreurs et les avertissements des [contrôles de sécurité](security_tab.md#security-tab).
- 📱 Sur un téléphone, les onglets n'affichent que leurs icônes ; le titre de la page nomme l'onglet ouvert.

### 🟠 Points et nombres : quoi regarder {: #attention }

Sans message, LibreFolio signale quelques points qu'un administrateur devrait regarder : un point ou un nombre sur **Paramètres** dans la barre latérale, puis sur l'onglet et sur la section à ouvrir.

| Ce qui s'est passé | Où regarder |
|---|---|
| Une tâche des données de marché a échoué trois fois de suite ou plus | **Paramètres Globaux** › **Tâche de mise à jour** |
| L'espace utilisé dépasse 90 % de sa limite | **Paramètres Globaux** › **Mémoire** |
| Une restauration a été annulée | **Sauvegarde** |
| Aucune sauvegarde saine depuis plus de 30 jours, ou aucune restante après qu'une restauration a fait de la place | **Sauvegarde** |

- 👁️ Ouvrez cet endroit et ses points s'éteignent, pour vous, sur tous vos appareils. Les autres administrateurs gardent les leurs.
- 🔁 Ils reviennent pour du nouveau : une autre restauration annulée, des échecs qui recommencent après une exécution réussie, l'espace de nouveau au-dessus du seuil après être passé dessous, ou 30 jours de plus sans sauvegarde.
- 🛡️ Le nombre des contrôles de sécurité est différent : il reste tant qu'ils ne sont pas résolus.

---

## 🔗 Voir aussi {: #related }

- 📝 **[Variables d'environnement](../configuration/index.md)** — Les paramètres qui résident plutôt dans le fichier `.env`
- 👥 **[Utilisateurs et invitations](../users/index.md)** — Les comptes de l'instance, les invitations et les liens de réinitialisation du mot de passe
- 👤 **[Préférences utilisateur](../../user/settings/preferences.md)** — Ce que chaque utilisateur peut modifier pour lui-même
- 🧑‍💻 Pour les développeurs : **[Système de paramètres](../../developer/architecture/settings/index.md)**,
  **[Registre des caches](../../developer/architecture/settings_cache.md)**,
  **[Planificateur de données de marché](../../developer/backend/scheduler/index.md)** et
  **[Contrôles de configuration](../../developer/architecture/security/configuration-checks.md#configuration-checks)**
