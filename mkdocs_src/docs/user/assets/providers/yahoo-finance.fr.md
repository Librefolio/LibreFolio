# <img src="https://s.yimg.com/cv/apiv2/myc/finance/Finance_icon_0919_250x252.png" alt=""> Yahoo Finance

Yahoo Finance couvre les actions, ETF, fonds, indices et cryptomonnaies des bourses du monde entier, et vous pouvez y effectuer une recherche par nom ou par ticker.

## 🔍 Ce qu'il propose

- **Prix actuel** : le dernier prix que Yahoo indique pour le ticker — sur certaines bourses, il est différé.
- **Historique** : ouverture, plus haut, plus bas, clôture et volume quotidiens, aussi loin que remonte Yahoo. Les clôtures sont enregistrées telles que la bourse les fournit, sans l'ajustement pour les dividendes versés depuis (une division est déjà intégrée dans les clôtures de Yahoo et est enregistrée comme un événement).
- **Dividendes et divisions** : enregistrés comme événements de l'actif. Pour une ligne londonienne cotée en pence, le dividende est enregistré en livres (1,95 pence correspond à 0,0195 GBP).
- **Recherche** : par nom ou par ticker.
- **Détails** : type, devise, ticker et, lorsque Yahoo le fournit, l'ISIN. La description, le secteur et la répartition sectorielle d'un fonds constituent les [données de profil](../detail/profile/index.md) de l'actif, que l'enrichisseur Yahoo lit.

## ✏️ Configuration

**Rechercher en Ligne** le configure pour vous. Manuellement, dans **Attribution du Fournisseur**, choisissez **Yahoo Finance**, réglez **Type d'Identifiant** sur **TICKER** et saisissez le ticker comme **Identifiant**. Il n'y a rien d'autre à renseigner.

| Actif | Ticker |
|-------|--------|
| Apple Inc. | `AAPL` |
| Vanguard FTSE All-World (Xetra) | `VWCE.DE` |
| iShares Core S&P 500 (Milan) | `CSSPX.MI` |
| Bitcoin en dollars américains | `BTC-USD` |

En dehors des États-Unis, ajoutez le suffixe de la bourse au ticker : `.DE` pour Xetra, `.MI` pour Milan, `.AS` pour Amsterdam.

De nombreuses lignes londoniennes (suffixe `.L`) sont cotées en pence, que Yahoo indique avec la devise `GBp`. LibreFolio enregistre la devise comme `GBP` et les prix tels que Yahoo les fournit, en pence ; un tel actif doit donc avoir **Unités par prix unitaire** à 100, sinon sa valeur ressort 100 fois trop élevée. Lorsque Yahoo indique `GBp`, choisir la ligne dans **Rechercher en Ligne** définit la valeur à 100, avec une note sous le champ, et **Demander au Fournisseur** propose cette valeur si le champ indique une autre valeur ([Vérifier les données du fournisseur](../create-edit/provider.md#provider-data-comparison)).

## ⚠️ Limites

- L'**ISIN** fonctionne aussi comme **Type d'Identifiant**, mais uniquement lorsque Yahoo peut le faire correspondre à un ticker : privilégiez le ticker.
- **Limitation connue : les divisions.** Après une division d'actions, Yahoo réécrit les clôtures passées (et les dividendes) selon le nouveau nombre d'actions. Pour la division 4:1 d'Apple du 31 août 2020, la clôture du 28 août 2020 est indiquée à 124,81 au lieu des 499 qu'elle valait réellement. Ainsi, la valeur d'une position les jours précédant une division peut ressortir divisée par le ratio de division (10 actions × 124,81 = 1 248 au lieu de 4 990), et le rendement bondit le jour de la division. LibreFolio enregistre ces clôtures telles que Yahoo les fournit.
- Yahoo peut limiter les requêtes fréquentes : LibreFolio suspend alors ces requêtes pendant un moment et continue d'afficher les derniers prix enregistrés. Certains tickers ont des jours manquants.

??? info "Données d'une version précédente"

    Les clôtures d'un actif Yahoo enregistrées par une version antérieure portent l'ajustement de dividende du jour où elles ont été lues, et les dividendes d'une ligne en pence sont exprimés en pence. Rien ne les réécrit de lui-même : sur la page Actifs, réglez la période sur **Tout** et cliquez sur le bouton ⟳ (**Synchroniser les prix**) de la carte de l'actif. Une boîte de dialogue avertit avant de remplacer les prix enregistrés, puis tout l'historique est relu de zéro. Cela ne modifie pas le comportement des divisions décrit ci-dessus.

## 🔗 Voir aussi

- 🔌 **[Fournisseurs d'actif](index.md)** — Comparez les fournisseurs
- 🛠️ **Pour les développeurs : [Fournisseur Yahoo Finance](../../../developer/backend/assets/provider_yahoo_finance.md)** — Requêtes, mise en cache et événements
