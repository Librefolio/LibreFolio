# 🔄 Synchronisation FX

Les paires associées à un fournisseur tirent leurs taux des sources officielles des banques centrales. LibreFolio les télécharge lorsque vous ajoutez une paire, à chaque demande de votre part et — si votre administrateur l'a activé — selon un calendrier.

---

## 🔄 Synchroniser toutes les paires

1. Sur la [page FX](index.md), choisissez la période dans le sélecteur de dates. Sélectionnez **Tout** pour tout l'historique.
2. Cliquez sur **Tout synchroniser**. La fenêtre **Synchroniser les taux FX** liste chaque paire avec un fournisseur : les paires à taux manuels uniquement n'ont rien à télécharger.
3. Cliquez sur **Lancer la synchronisation**.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="sync-progress" alt="Progression de la synchronisation" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📊 Lire les résultats

- Chaque ligne affiche une paire, le fournisseur qui a répondu, **↓** les taux téléchargés et **Δ** les taux nouveaux ou modifiés.
- Une ligne orange signifie que le fournisseur n'a envoyé aucun taux pour la période ; une ligne rouge signifie que la synchronisation a échoué. Survolez le message pour le lire en entier, puis cliquez sur le bouton ↻ de la ligne pour réessayer cette paire.
- Le résumé en bas indique combien de paires ont été synchronisées et les totaux. **Réessayer les N échecs** relance toutes les paires en échec.
- Un historique long peut demander plus de temps : si la fenêtre signale *La requête a expiré*, augmentez son **Délai d'attente**, puis cliquez sur **Réessayer les N échecs**.

---

## 🎯 Synchroniser une seule paire

- Sur la page FX, le bouton **Synchroniser** de la carte d'une paire, ou de sa ligne de tableau, télécharge les taux de cette paire pour la période sélectionnée. Un message indique le résultat.
- Sur la [page de détail](detail/index.md) de la paire, **Synchroniser** ouvre la fenêtre de synchronisation pour la paire et pour toute paire ou tout actif auquel vous la comparez sur le graphique.

**Synchroniser** est grisé pour les paires à taux manuels uniquement.

---

## ⏳ Une seule synchronisation par paire à la fois

Une paire ne peut être synchronisée que par une seule requête à la fois. Tant qu'une paire est en cours de synchronisation, tous ses boutons **Synchroniser** sont désactivés — sur sa carte, dans sa ligne de tableau, sur sa page, ainsi que **Démarrer** dans la fenêtre de synchronisation lorsque celle-ci la couvre — et affichent **Une synchronisation d'EUR/USD est déjà en cours : attendez qu'elle se termine.** Rien n'est mis en file d'attente : à la fin de la synchronisation, les boutons réapparaissent et vous pouvez lancer la suivante. **Tout synchroniser** compte comme une synchronisation de chaque paire couverte, de sorte qu'une synchronisation plus courte d'une seule paire ne peut pas démarrer pendant celle-ci.

Il en va de même entre les onglets du navigateur et entre les utilisateurs : le serveur refuse une seconde synchronisation d'une paire déjà en cours, et l'application l'indique dans les mêmes termes. La synchronisation automatique (elle s'exécute aux jours et aux heures définis par l'administrateur) laisse à votre synchronisation la paire que vous êtes en train de synchroniser et prend en charge les autres.

## ⚠️ Ce qu'une synchronisation modifie

- Les dates de la période déjà enregistrées prennent la valeur du fournisseur ; les dates manquantes sont ajoutées. Avant de démarrer, la fenêtre vous avertit lorsque la période contient déjà des taux enregistrés, et pour combien de paires concernées.
- Les dates situées en dehors de la période restent inchangées.
- Si la première route d'une paire échoue, LibreFolio essaie la suivante : voir [Configuration du fournisseur](detail/provider.md).

!!! warning "Le fournisseur a le dernier mot"

    Une synchronisation écrase les taux que vous avez modifiés à la main au sein de sa période. Pour conserver vos propres taux, utilisez une paire sans fournisseur (taux manuels uniquement).

??? tip "🕰️ Historique plus ancien manquant — quand le graphique d'une paire commence plus tard que prévu"

    Une paire que vous ajoutez avec un fournisseur télécharge automatiquement tout son historique. Si le graphique d'une paire plus ancienne démarre plus tard que le début de l'historique du fournisseur, réglez la période de la page FX sur **Tout** et cliquez une fois sur **Tout synchroniser** : LibreFolio télécharge tout ce que les fournisseurs publient, jusqu'à aujourd'hui.

---

## 🕐 Synchronisation automatique

Lorsque votre administrateur active le planificateur en arrière-plan, LibreFolio actualise de lui-même les taux récents de chaque paire associée à un fournisseur, aux moments choisis par votre administrateur : voir [Planificateur de données de marché](../../admin/settings/scheduler.md#market-data-scheduler).

---

## 🔗 Voir aussi

- ➕ **[Ajouter une paire](add-pair.md)** — Routes directes et chaînées
- 🔌 **[Fournisseurs FX](providers/index.md)** — Les banques centrales auprès desquelles LibreFolio lit les taux
- ⚙️ **[Configuration du fournisseur](detail/provider.md)** — Routes, priorités et fallbacks d'une paire
- 🧑‍💻 Pour les développeurs : **[Configuration et routage FX](../../developer/backend/fx/configuration/index.md)**
