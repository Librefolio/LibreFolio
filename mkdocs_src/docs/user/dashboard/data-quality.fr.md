# 🌡️ Bannière de qualité des données {: #data-quality-banner }

Vos chiffres ne valent que ce que valent les prix et taux de change qui les sous-tendent. Lorsqu'un prix ou un taux manque ou est obsolète à la date de fin, une bannière au-dessus des cartes KPI nomme les actifs ou les paires de devises concernés, et ses boutons corrigent ce qui peut l'être depuis ici.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="data-quality-banner" alt="Bannière de qualité des données du tableau de bord avec liens par actif : deux actifs aux prix obsolètes et une paire avec des taux de change manquants" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💲 Prix {: #prices }

### 🕰️ Valorisé au dernier achat ou à la dernière vente {: #latest-trade }

Un actif sans fournisseur de prix (saisi à la main, comme un projet de crowdfunding immobilier) est valorisé au prix de son dernier achat ou de sa dernière vente, sauf si vous saisissez vous-même un prix plus récent. C'est intentionnel : aucun avertissement.

Un actif qui dispose bien d'un fournisseur de prix mais n'a toujours pas de prix de marché à la date de fin, plus de deux semaines après votre premier achat, est valorisé de la même manière en attendant, et la bannière le liste : une obligation achetée à l'émission, avant sa première cotation, par exemple.

### 🧾 Valorisé au coût {: #valued-at-cost }

Un ajustement enregistre ce que les unités ont coûté, jamais un prix, et un transfert fait de même, à une exception près :

- **Un transfert vers un actif qui n'a encore rien d'autre** — aucun prix de marché, aucun achat ni vente, aucun ajustement, aucune sortie antérieure. Le coût que vous lui avez attribué compte comme son prix, une estimation, jusqu'à ce qu'un prix ou une opération réelle le remplace. Sa valeur évolue avec le taux de change de chaque jour, et la bannière le traite comme un actif valorisé à son dernier achat ou à sa dernière vente : avec un fournisseur de prix, il est listé à partir de deux semaines après l'arrivée du transfert.
- **Un actif coté déplacé entre vos courtiers** conserve son prix de marché.
- **Un actif sans aucun prix** (aucun prix de marché, aucun achat ni vente et aucun transfert de ce type, comme un actif reçu via un ajustement) est valorisé à ce qu'il vous a coûté, lorsque ce coût est connu, sans plus-value ni moins-value latentes. Pour un actif manuel, c'est intentionnel ; avec un fournisseur de prix, la bannière le liste comme *valorisé au coût* à partir de deux semaines après votre première acquisition, jusqu'à ce qu'il obtienne un prix.

### 🔄 Prix obsolètes {: #old-prices }

Un actif qui dispose d'un fournisseur de prix et dont le dernier prix est **vieux de plus d'une semaine** à la date de fin est listé. Cliquez sur **Synchroniser les prix** : l'avertissement disparaît une fois les prix à jour. Les actifs manuels ne sont jamais signalés de cette manière, puisqu'il n'y a rien à synchroniser.

---

## 💱 Taux de change {: #rates }

### 🔄 Taux obsolètes {: #old-rates }

Lorsque le portefeuille est valorisé à la date de fin avec un taux dont la dernière valeur stockée est **vieille de plus d'une semaine**, une ligne liste les paires, avec un seul bouton **Synchroniser les taux** pour toutes. Si le fournisseur n'a pas encore de taux plus récent, une alerte l'indique au lieu d'un simple message de succès, par exemple *Le fournisseur n'a pas encore de taux plus récents pour USD → EUR : réessayez plus tard* ; la ligne disparaît dès qu'un taux plus récent est stocké.

### 🕳️ Taux manquants {: #missing-rates }

Chaque transaction jusqu'à la date de fin est convertie au taux de sa propre date, et ce que vous détenez, y compris les liquidités dans une autre devise, au taux de chaque jour de la période affichée. Lorsqu'une paire avec un fournisseur n'a **aucun taux** pour certaines de ces dates, la bannière la liste avec l'intervalle des dates manquantes.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="data-quality-sync-rates" alt="La bannière de qualité des données avec le bouton Synchroniser les taux au-dessus d'une ligne nommant deux paires et l'intervalle de leurs dates manquantes" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Un montant est converti avec le dernier taux à sa date ou avant, aussi ancien soit-il. Les dates manquantes se situent donc *avant* le premier taux stocké de la paire, souvent bien avant la période affichée : chaque transaction passée compte dans les totaux tels que votre P&L total et votre coût d'achat.

Cliquez sur **Synchroniser les taux** pour les remplir :

- LibreFolio télécharge cet intervalle avec **une semaine supplémentaire de chaque côté** (jamais au-delà d'aujourd'hui), quelle que soit la période affichée par le tableau de bord. La semaine supplémentaire couvre les week-ends et les jours fériés : un jour à la limite de l'intervalle prend le taux du jour ouvré précédent.
- Une fois le téléchargement terminé, le tableau de bord s'actualise et un message indique le résultat pour chaque paire.
- Si les mêmes paires sont encore signalées, le fournisseur n'a pas de taux pour ces dates, généralement parce qu'elles précèdent le début de son historique. Le message l'indique : saisissez ces taux à la main dans l'[Éditeur de données](../fx/detail/data-editor.md) de la paire.

Les paires avec uniquement des taux manuels (sans fournisseur) reçoivent leur propre avertissement : son bouton **Voir FX** ouvre la page de la première paire qu'il liste, où vous ajoutez vous-même les taux.

!!! tip "Remplir tout l'historique d'une paire en une seule fois"

    Ouvrez la [page FX](../fx/index.md), choisissez la plage **Toutes** et cliquez sur [Tout synchroniser](../fx/sync.md) : LibreFolio télécharge tout ce que les fournisseurs publient pour vos paires, jusqu'à aujourd'hui. Une paire que vous ajoutez avec un fournisseur le fait d'elle-même — voir [Ajouter une paire de devises](../fx/add-pair.md).

---

## 🧾 Données à corriger dans vos transactions {: #fix-transactions }

### ❓ Coût d'achat manquant {: #missing-cost }

Un transfert ou un ajustement a fait entrer des unités sans coût de base. LibreFolio ne peut pas savoir combien ces unités ont coûté, il les compte donc à zéro dans votre coût d'achat et affiche le coût moyen et le P&L latent de cette position comme indisponibles (`—`). Pour corriger, retrouvez ce transfert ou cet ajustement parmi vos [transactions](../transactions/index.md) et indiquez-lui son coût de base.

### 🔤 Codes de devise qui ne sont pas des codes ISO {: #non-iso-codes }

LibreFolio n'enregistre que des codes tels que `EUR`. Un montant sous forme de nombre ou de nom, tel que `978` ou `EURO`, ne peut pas être converti, et une ligne qui le contient ne peut pas être enregistrée à nouveau après une modification tant que son code n'a pas été corrigé. L'avertissement nomme la valeur et le code qu'elle représente (`978` est `EUR`), et ne propose aucun taux de change à ajouter, puisqu'aucun ne serait utile.

- Lorsque la valeur est votre propre devise par défaut, l'avertissement vous indique de la choisir à nouveau dans **Paramètres › Préférences**.
- Votre administrateur peut lister toutes ces valeurs avec `./dev.py db currencies` ([Codes de devise qui ne sont pas des codes ISO](../../admin/cli_tools/currency_codes.md#currency-codes)).

??? info "Données d'une version antérieure"

    Ces codes ont été enregistrés tels qu'ils ont été saisis par une version antérieure de LibreFolio.

---

## ℹ️ Transferts entre courtiers dont les parts de propriété diffèrent {: #different-shares }

La bannière les signale sans vous demander de corriger quoi que ce soit. Chaque côté du transfert est compté à hauteur de la [part de propriété](../brokers/sharing.md) de son propre courtier, de sorte que ce qui quitte un courtier et ce qui parvient à l'autre diffèrent, et LibreFolio compte cette différence comme un gain ou une perte.

!!! example "Un transfert depuis un courtier partagé"

    Vous déplacez 1 000 € d'un courtier que vous détenez à 50 % vers un autre que vous détenez à 100 %. Dans vos totaux, 500 € sortent et 1 000 € arrivent : la différence de 500 € compte comme un gain.

---

## 🔗 Liens connexes

- 📊 **[Tableau de bord](index.md)** — la page sur laquelle s'affiche la bannière
- 💱 **[Synchronisation FX](../fx/sync.md)** — téléchargement des taux de change
- 🤝 **[Partage entre courtiers](../brokers/sharing.md)** — parts de propriété
