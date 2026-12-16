# 🕐 Planificateur de données de marché {: #market-data-scheduler }

Le planificateur met à jour les prix, les taux de change et les profils d'actifs de lui-même, même lorsque personne n'est connecté :

- 💰 **Rafraîchissement des prix courants** — toutes les quelques minutes, le dernier prix de chaque actif actif disposant d'un fournisseur de prix.
- 📊 **Synchronisation de l'historique** — les jours et aux heures que vous choisissez, les prix quotidiens de ces actifs et les taux de chaque paire FX disposant d'un fournisseur, sur au moins l'**Horizon de rétrospection**, pour combler les lacunes.

    Si le dernier prix ou taux enregistré est plus ancien, il remonte jusqu'à ce jour, sur un an au maximum ; un actif sans aucun prix enregistré ne reçoit que l'horizon : le planificateur ne télécharge jamais tout un historique. Les paires dotées uniquement de taux manuels sont ignorées.
- 🪪 **Lecture des profils d'actifs** — une fois par semaine, par défaut le samedi à `03:00`, le [profil](../../user/assets/detail/profile/index.md) de chaque actif actif disposant d'au moins un enrichisseur : description, pays, secteurs, frais, coupons… Les profils changent rarement : une fois par semaine suffit. Une source qui répond « trop de requêtes » est interrogée une fois de plus, après sa pause.

Serveur éteint ou en veille à l'heure de la synchronisation : la synchronisation manquée s'exécute dès que le serveur est de retour, sans attendre l'heure suivante. Un serveur éteint pendant des semaines comble tout son retard. Une lecture de profil manquée au cours des sept derniers jours s'exécute elle aussi dès que le serveur est de retour.

---

## ⚙️ Configurer la planification {: #configure-the-schedule }

**Où :** **Paramètres globaux › Tâche de mise à jour › Configuration de la planification › Configurer…**, avec l'onglet déverrouillé. La boîte de dialogue possède son propre bouton **Enregistrer**.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
 <img class="gallery-img" data-category="settings" data-name="scheduler-config" alt="La boîte de dialogue Configuration de la planification : l'horloge UTC du serveur, le fuseau horaire, l'intervalle de rafraîchissement, les heures et jours de synchronisation et l'horizon de rétrospection" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Champ | Défaut | Ce qu'il définit |
|---|---|---|
| **Fuseau horaire** | `UTC` | Le fuseau horaire des heures et des jours ci-dessous ; à côté, l'horloge UTC du serveur. Avant le premier enregistrement de la planification, `LIBREFOLIO_DEFAULT_TIMEZONE` **dans le fichier `.env`** décide, si elle est définie ; dès le premier enregistrement, c'est votre valeur qui prime, même lorsqu'il s'agit à nouveau de `UTC` ([Variables d'environnement](../configuration_accounts/sign_ups.md#accounts)). |
| **Rafraîchir toutes les** | 10 minutes | La fréquence de rafraîchissement des prix courants, de 1 à 1440 minutes. |
| **Heures de synchronisation** | `06:00`, `23:00` | Quand la synchronisation de l'historique s'exécute ; **Ajouter une heure** ajoute un créneau. |
| **Jours de synchronisation** | Lun à Sam | Les jours de la synchronisation de l'historique. |
| **Horizon de rétrospection** | 14 jours | Combien de jours passés chaque synchronisation vérifie au minimum, de 1 à 365. Elle remonte plus loin, jusqu'à un an, lorsque le dernier prix ou taux enregistré est plus ancien. |
| **Heures de lecture** | `03:00` | Sous **Lecture des profils d'actifs** : quand la lecture hebdomadaire des profils s'exécute ; **Ajouter une heure** ajoute un créneau. |
| **Jours de lecture** | Sam | Sous **Lecture des profils d'actifs** : les jours de la lecture des profils. |

Conservez au moins une heure et un jour, pour la synchronisation de l'historique comme pour la lecture des profils. Une synchronisation après la clôture des marchés (par exemple `22:00`) obtient les données les plus complètes.

??? warning "🌍 Changer le fuseau horaire — les tâches se déplacent dans le temps"

    Les heures et les jours conservent leurs valeurs mais se comptent dans le nouveau fuseau horaire : les tâches s'exécutent à un autre moment. Elles suivent aussi l'heure d'été du fuseau : `06:00` en `Europe/Rome` s'exécute à 05:00 UTC en hiver et à 04:00 UTC en été.

---

## 📜 Lire le journal du planificateur {: #read-the-scheduler-log }

**Où :** **Paramètres globaux › Tâche de mise à jour › État du planificateur**. Seuls les administrateurs lisent l'état et le journal.

La ligne affiche le dernier rafraîchissement des prix courants, avec un point pour son résultat.

Tant qu'une nouvelle tentative est en attente, une ligne supplémentaire en donne l'heure : **Échec : prochaine tentative à …** après un rafraîchissement qui n'a pas pu aboutir, sinon **Éléments en pause : nouvelle tentative à …** pour les prix différés parce que leur fournisseur était en pause. Après plusieurs rafraîchissements d’affilée qui n'ont pas abouti, une ligne rouge dit combien : **3 exécutions échouées d’affilée**.
Cliquez sur la ligne (ou sur **Détails…**) : le **Journal d'exécution du planificateur** s'ouvre.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
 <img class="gallery-img" data-category="settings" data-name="scheduler-log" alt="Le Journal d'exécution du planificateur : une exécution de Synchronisation de l'historique avec des éléments en échec et une exécution de Prix courant sans aucun succès, sous les filtres par tâche, statut et période" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- Chaque entrée correspond à une exécution : tâche (la lecture hebdomadaire est **Lecture des profils**), heure, durée et nombre d'éléments réussis. 🟢 **OK** : tous, ou rien à faire ; 🟡 **Partiel** : certains ont échoué, ou ont été différés parce que leur fournisseur s'est mis en pause après trop de requêtes ; 🔴 **Erreur** : aucun n'a réussi et aucun n'a été différé.
- Cliquez sur une entrée : chaque actif ou paire FX, son fournisseur et les prix modifiés (**Delta**). Survolez une erreur pour la lire en entier ; double-cliquez (appui long sur un téléphone) pour la copier.
- Un élément différé affiche une icône de pause et **Différé : fournisseur en pause** : survolez le libellé pour lire le message du fournisseur. L'entrée compte les éléments différés avec ⏸, à côté de ✓ et ✗ (par exemple `3/5 ✓ · 1 ⏸ · 1 ✗`), et **Nouvel essai à** dans l'en-tête donne l'heure de la nouvelle tentative. Un élément différé dont le fournisseur a indiqué combien attendre donne aussi sa propre heure, **Nouvel essai à …**, à côté de **Différé**.
- Filtrez par tâche, statut ou période, de la dernière heure aux 30 derniers jours. Seules les exécutions les plus récentes sont conservées.
