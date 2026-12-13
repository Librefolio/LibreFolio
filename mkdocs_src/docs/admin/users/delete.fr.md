# 🗑️ Supprimer un compte {: #delete }

Une suppression retire le compte et les courtiers dont il est l'unique propriétaire, avec leurs transactions. Avant de confirmer, la boîte de dialogue montre ce qui disparaîtrait et propose de désactiver le compte à la place.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-delete-dialog" alt="La fenêtre Supprimer d'un compte : les courtiers qui seraient supprimés et ceux qui restent, avec Désactiver comme alternative"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🗑️ Le supprimer {: #delete-steps }

**Où :** la ligne du compte, bouton **Supprimer**. Pour un administrateur, **Retirer administrateur** d'abord ; pas pour l'administrateur initial [en attente de son lien de configuration](waiting.md#cancel-setup), que vous supprimez directement. La ligne de commande ne supprime pas les comptes.

La suppression suit la même règle que la suppression de son propre compte ([Profil](../../user/settings/profile/index.md)) :

1. Pour un compte actif, la boîte de dialogue propose d'abord **Désactiver** comme alternative.

    Cela conserve tous les courtiers et toutes les transactions et peut être annulé ; le compte ne se connecte simplement plus.

2. La boîte de dialogue montre ce que la suppression emporterait :

    - **Supprimés, avec toutes leurs transactions et fichiers** : les courtiers dont le compte est l'unique propriétaire, chacun avec son nombre de transactions. Ils sont supprimés aussi pour les utilisateurs avec qui il les partageait. S'il n'y en a aucun : *Aucun courtier n'est supprimé* ;
    - **Courtiers partagés qui restent (seul l'accès disparaît)** : les autres courtiers que le compte peut ouvrir, avec son rôle sur chacun ;
    - un avertissement lorsque des transactions sur d'autres courtiers sont des moitiés de transferts avec les courtiers supprimés : elles restent, sans l'autre moitié.

      Un transfert reçu devient un ajustement à son coût ; un transfert envoyé vers l'un de ces courtiers devient un ajustement qui retire les actifs du courtier qui les a envoyés, sans valeur : leur coût compte comme une perte réalisée sur ce courtier ([Modifier ou supprimer un courtier](../../user/brokers/index.md)).

3. Saisissez le nom d'utilisateur du compte, puis cliquez sur **Supprimer définitivement**.

    Le compte, ses paramètres et les courtiers listés sont supprimés immédiatement.

!!! danger "La suppression d'un compte est irréversible"

    Quiconque est connecté avec ce compte est déconnecté à la requête suivante. Si la suppression échoue pour une raison technique, rien n'est supprimé. Si la boîte de dialogue ne peut pas charger ce que la suppression emporterait, elle ne vous laisse pas supprimer : fermez-la et réessayez.

Fonctionnement de la règle : [Suppression d'un compte](../../developer/architecture/access_control/account_deletion.md#admin-account-deletion), pour les développeurs.
