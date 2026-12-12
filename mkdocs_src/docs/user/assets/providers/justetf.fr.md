# <img src="https://www.justetf.com/android-chrome-144x144.png?v2" alt=""> justETF

justETF fournit les cours des ETF européens d'après leur ISIN, en euros, en dollars américains, en francs suisses ou en livres sterling.
La description d'un fonds et sa distribution géographique et sectorielle proviennent de ses
[données de profil](../detail/profile/index.md), que l'enrichisseur justETF lit.

## 🔍 Ce qu'il propose

- **Prix actuel** : en EUR, le prix live de la bourse gettex ; lorsqu'il n'y en a pas — et
  toujours en USD, CHF et GBP — le dernier cours journalier.
- **Historique** : les cours de clôture quotidiens dans la devise de votre choix.
- **Dividendes** : les distributions affichées dans le graphique du fonds deviennent des événements de dividende.
- **Recherche** : par nom, ticker, WKN ou ISIN, parmi les ETF répertoriés sur justETF.
- **Détails** : le type, l'ISIN et le ticker.

## ✏️ Configurer

**Recherche en ligne** le configure pour vous. Manuellement, dans **Attribution du fournisseur** :

1. Choisissez **JustETF** comme **Fournisseur**.
2. Saisissez l'**ISIN** du fonds, par exemple `IE00B4L5Y983` (iShares Core MSCI World).
3. Dans **Devise du prix**, choisissez `EUR` (par défaut), `USD`, `CHF` ou `GBP` : chaque prix de l'actif est
   stocké dans cette devise.

### 💱 Choisir la devise lors de la recherche {: #search-currency }

Chaque ETF apparaît quatre fois dans les résultats, une fois par devise : 🇪🇺 EUR, 🇺🇸 USD, 🇨🇭 CHF et
🇬🇧 GBP — sauf si vous avez choisi une [devise préférée](#preferred-currency). 👑 marque la devise propre
du fonds, celle dans laquelle sa NAV est calculée — pas nécessairement celle dans laquelle vous négociez. Une ligne en bas
des résultats le signale chaque fois qu'un résultat affiche 👑.

justETF convertit les prix en USD, CHF et GBP avec ses propres taux de change. Votre devise de référence
est-elle une autre devise ? Choisissez l'une des quatre : LibreFolio convertit avec ses propres
[taux de change](../../fx/index.md).

### ⭐ Votre devise préférée {: #preferred-currency }

Vous choisissez toujours la même devise ? Choisissez-la une fois comme **Devise préférée**, sous **JustETF** dans
**Paramètres › Plugins**, ou avec **Configurer** à côté du fournisseur dans la boîte de dialogue de l'actif. Vos
recherches affichent alors chaque ETF une seule fois, dans cette devise, avec 👑 uniquement sur les fonds dont la NAV est calculée dans cette devise.
**Toutes les devises**, l'option par défaut, affiche les quatre devises.

Il s'agit d'un paramètre personnel : il ne modifie que vos propres recherches, jamais un prix ni un actif que vous détenez déjà.
Voir [Paramètres des plugins](../../settings/plugins/search-preferences.md#search-preferences).

## ⚠️ Limites

- ISIN uniquement : pour un ticker, utilisez [Yahoo Finance](yahoo-finance.md).
- Seul le prix en EUR est live.
- LibreFolio lit le site web de justETF : une modification de leur côté peut interrompre la mise à jour des prix jusqu'à ce que LibreFolio
  soit mis à jour.

## 🔗 Liens connexes

- 🔌 **[Fournisseurs d'actifs](index.md)** — Comparez les fournisseurs
- 🧩 **[Paramètres des plugins](../../settings/plugins/index.md)** — Votre devise préférée dans la recherche
- 🛠️ **Pour les développeurs : [Fournisseur JustETF](../../../developer/backend/assets/provider_justetf.md)** — Prix live, graphiques et mise en cache
