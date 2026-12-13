# 📅 Événements sur les actifs

Les événements sur les actifs représentent des **opérations sur titres ou des événements financiers planifiés** qui affectent un actif de manière globale — indépendamment du portefeuille d’un investisseur particulier. Ils se distinguent des [transactions](../transaction-types/index.md), qui suivent ce qui se passe au niveau du portefeuille (par exemple, l’achat ou la vente d’actions par un utilisateur).

Comprendre les événements sur les actifs est essentiel pour une analyse précise des prix, le calcul du rendement total et l’interprétation des graphiques historiques.

---

## 📊 Vue d’ensemble des types d’événements

| Type | Emoji | Impact sur le prix | Actifs typiques | Détails |
|------|-------|----------------|----------------|---------|
| **Dividende** | 💰 | Le prix baisse du montant du dividende (date ex-dividende) | Actions, ETF | [📖](dividend.md) |
| **Intérêt** | 📈 | L’intérêt couru réduit le rendement restant | Obligations, Prêts, Titres à revenu fixe | [📖](interest.md) |
| **Division** | ✂️ | Le prix est divisé, la quantité est multipliée | Actions, ETF | [📖](split.md) |
| **Ajustement de prix** | 📊 | Modification algébrique (+/−) de la juste valeur | Obligations, Actifs illiquides | [📖](price-adjustment.md) |
| **Règlement à l’échéance** | 🏁 | Remboursement final du capital, aucune valorisation ultérieure | Obligations, Dépôts à terme | [📖](maturity-settlement.md) |

---

## 🔄 Événements vs Transactions

| Concept | Événements | Transactions |
|---------|--------|-------------|
| **Portée** | Globale — affecte l’actif lui-même | Personnelle — affecte le portefeuille d’un utilisateur |
| **Exemple** | « Apple a déclaré un dividende de 0,25 $ le 10 mai 2024 » | « J’ai reçu 12,50 $ de mes 50 actions AAPL » |
| **Effet sur le graphique** | Marqueur sur le graphique des prix | Non visible sur le graphique des prix |
| **Qui les crée** | Fournisseur (automatique) ou utilisateur (manuel) | Importation depuis les rapports de courtier (BRIM) |

---

## ⚙️ Sources des événements

### 🤖 Générés par le fournisseur (automatique)

Certains fournisseurs produisent des événements lors de la synchronisation des données :

- **Investissement programmé** : génère des événements `INTEREST` et `MATURITY_SETTLEMENT` à partir du calendrier d’intérêts configuré (`PRICE_ADJUSTMENT` reste un événement manuel : le plugin ne fait que le lire pour l’intégrer à la valeur courante)
- **Yahoo Finance** : peut produire des événements `DIVIDEND` à partir des données historiques et des événements `SPLIT` à partir des ratios de division
- **justETF** : produit des événements `DIVIDEND` à partir des données du graphique (historique de distribution de l’ETF)

Les événements générés par un fournisseur possèdent un `provider_assignment_id` et sont automatiquement actualisés lors de la synchronisation : les lignes stockées pour le même actif et la même affectation de fournisseur sont appariées par `date + type` et mises à jour, ajoutées ou supprimées (lorsque le fournisseur en envoie moins) afin de correspondre à la liste entrante. Il n’existe aucune contrainte d’unicité sur `asset_id + date + type` ; ainsi, un événement manuel et un événement automatique peuvent coexister à la même date et pour le même type.

### ✏️ Créés par l’utilisateur (manuel)

Les événements peuvent être ajoutés manuellement via l’**Éditeur de données** ou l’**Import CSV**. Les événements manuels n’ont pas de `provider_assignment_id` et ne sont jamais supprimés automatiquement lors de la synchronisation.

---

## 📈 Marqueurs d’événements sur le graphique

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-events" alt="Graphique de détail de l’actif avec les marqueurs d’événements">
</div>

Les événements apparaissent sous forme de **marqueurs colorés** sur le graphique des prix interactif. Chaque type d’événement possède une couleur et une forme distinctes : un losange pour l’intérêt, un triangle pour le dividende, un rectangle pour l’ajustement de prix, un rectangle arrondi pour le règlement à l’échéance, une flèche pour la division. Survolez un marqueur pour afficher tous les détails (date, type, valeur, devise, notes).

Un double-clic sur un marqueur d’événement, lorsque l’Éditeur de données est ouvert, fait **défiler directement jusqu’à la ligne de cet événement** dans l’onglet Événements.

---

## 🔗 Voir aussi

- 📈 **[Graphique interactif](../../../user/assets/detail/chart.md)** — Marqueurs d’événements sur le graphique
- ✏️ **[Éditeur de données](../../../user/assets/detail/data-editor.md)** — Gestion manuelle des événements
- 💸 **[Types de transactions](../transaction-types/index.md)** — Opérations au niveau du portefeuille
