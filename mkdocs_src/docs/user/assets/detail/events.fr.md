# 📅 Événements d'actif

Les événements d'actif affectent l'actif lui-même, pour tous ses détenteurs : un dividende, une division, un paiement d'intérêts. Ce ne sont pas vos [transactions](../../../financial-theory/instruments/transaction-types/index.md), qui enregistrent ce qui se passe dans votre portefeuille.

---

## 📊 Types d'événements

Chaque type, avec son effet sur le prix et sa page de théorie :

- 💰 **Dividende** (`DIVIDEND`) — espèces versées par une action ou un ETF ; le prix baisse d'environ ce montant à la date de détachement → [📖](../../../financial-theory/instruments/asset-events/dividend.md)
- 📈 **Intérêt** (`INTEREST`) — intérêts payés par une obligation, un prêt ou un dépôt ; la valeur baisse du montant payé → [📖](../../../financial-theory/instruments/asset-events/interest.md)
- ✂️ **Division** (`SPLIT`) — les unités sont divisées ; leur nombre change, pas la valeur totale → [📖](../../../financial-theory/instruments/asset-events/split.md)
- 📊 **Ajustement de prix** (`PRICE_ADJUSTMENT`) — une variation de valeur sans flux de trésorerie, à la hausse ou à la baisse : une dépréciation, une décote, une réévaluation → [📖](../../../financial-theory/instruments/asset-events/price-adjustment.md)
- 🏁 **Règlement à Échéance** (`MATURITY_SETTLEMENT`) — l'actif arrive à échéance et rembourse son capital ; sa valeur cesse d'évoluer → [📖](../../../financial-theory/instruments/asset-events/maturity-settlement.md)

Les codes entre parenthèses sont ceux qu'attend un [import CSV](data-editor.md#import-from-csv).

---

## 📈 Les événements sur le graphique

En mode **Prix**, les événements apparaissent sous forme de marqueurs sur le [graphique des prix](chart.md), chaque type ayant sa propre forme : un triangle pour un dividende, un losange pour les intérêts, un carré pour un ajustement de prix, un carré arrondi pour l'échéance, une flèche pour une division. Survolez un marqueur pour voir sa date, son type, son montant et ses notes. Le montant indique pour combien d'unités le prix est coté, et quand plusieurs événements tombent le même jour, une seule infobulle les liste tous.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-events" alt="Graphique d'actif avec un marqueur d'événement survolé">
</div>

- **Dans une autre devise**, le montant est converti, avec le montant d'origine en dessous ; un événement qui ne peut pas être converti est masqué.
- **Les actifs comparés** affichent eux aussi leurs événements, dans la couleur de leur ligne.

---

## ⚙️ D'où viennent les événements

- **Depuis un fournisseur**, à chaque synchronisation : les dividendes et les divisions de [Yahoo Finance](../providers/yahoo-finance.md), les dividendes de [justETF](../providers/justetf.md), et, depuis [Investissement programmé](../providers/scheduled-investment.md), les paiements d'intérêts et le règlement final à l'échéance de **Générer Coupon**, ainsi que les événements listés dans son calendrier d'intérêts (**Ajouter un Événement** dans le formulaire de l'actif).
- **Par vous** : dans l'onglet **Événements** de l'[Éditeur de données](data-editor.md), un par un ou depuis un fichier CSV, ou avec **+ Nouvel événement** dans le champ **Événement Lié** d'une transaction ([ci-dessous](#new-event)).

Une synchronisation actualise les événements du fournisseur et ne touche jamais aux vôtres. Un événement de fournisseur est en lecture seule dans l'éditeur, et sa suppression ne dure que jusqu'à ce que le fournisseur le renvoie : pour modifier les événements d'un Investissement programmé, modifiez son calendrier d'intérêts. Retirer le fournisseur (**Pas de Fournisseur** dans le [formulaire de l'actif](../create-edit/edit.md)) supprime ses événements et détache les transactions qui leur étaient liées (les transactions sont conservées). Le seul refus : une division générée par le fournisseur à laquelle sont liés des ajustements sans coût d'achat, qui deviendraient des acquisitions à coût inconnu ; donnez-leur d'abord un coût.

### ✨ Nouvel événement à partir d'une transaction {: #new-event }

**+ Nouvel événement**, dans le champ **Événement Lié** d'un dividende, d'un intérêt ou d'un ajustement, crée un événement pour l'actif de la transaction et le lie à la transaction. Pour un dividende ou un intérêt, le **Montant** est proposé par unité, comme un événement le conserve : l'encaissement divisé par la quantité que vous déteniez au début de cette journée, multiplié par la base de cotation (12,50 encaissés sur 2 000 de nominal coté pour 100 : 12,50 ÷ 2 000 × 100 = 0,625). Si vous ne déteniez rien ce jour-là, ou si la devise diffère de celle de l'actif, il reste vide ; dans l'espace de travail groupé, il reste aussi vide lorsqu'un brouillon modifie cet actif chez ce courtier. Vérifiez-le, ce n'est qu'une proposition. Il n'écrase jamais un événement : si l'actif en possède déjà un de ce type à cette date, saisi manuellement ou par un fournisseur de données, rien n'est enregistré et la fenêtre affiche ce qui existe sous *Cet événement existe déjà*. Pour chaque événement : son type, sa date, son montant et ses notes, sa provenance et le nombre de transactions qui y sont liées. Choisissez ensuite :

La fenêtre ne propose que les événements que ce type de transaction peut lier : un dividende accepte un dividende, un intérêt accepte un intérêt ou une échéance, un ajustement accepte une division ou un ajustement de prix.

- **Utiliser celui-ci** — lie cet événement à la transaction et ne change rien d'autre.
- **Modifier celui-ci** — uniquement pour un événement saisi manuellement : la fenêtre devient *Modifier événement pour …*, remplie avec les valeurs de cet événement. Modifiez ce dont vous avez besoin et cliquez sur **Enregistrer** : ce même événement est mis à jour, y compris pour les transactions qui y sont déjà liées, et cette transaction y est liée.
- **Annuler** — retour au formulaire, avec ce que vous avez saisi (le bouton **Annuler** en bas ferme la fenêtre).

Un événement provenant d'un fournisseur de données n'offre que **Utiliser celui-ci**, avec une note : le fournisseur met à jour ses propres événements. Il n'est pas possible d'ajouter ici un second événement du même type à la même date. Dans l'[Éditeur de données](data-editor.md), en revanche, une nouvelle ligne ou une ligne CSV portant la date et le type de l'un de vos événements met à jour cet événement.

Après **Modifier celui-ci**, le champ **Événement Lié** affiche l'événement avec ses nouvelles valeurs.

---

## 🧮 Les événements dans un Investissement programmé

Pour un [Investissement programmé](../providers/scheduled-investment.md#how-value-is-calculated), les événements font partie du prix lui-même :

$$
P(d) = V_0 + I(d) - \sum \text{Intérêts} + \sum \text{Ajustements de prix}
$$

avec $V_0$ la valeur initiale et $I(d)$ les intérêts courus à ce jour. Pour un actif valorisé au marché, les événements expliquent seulement les mouvements du prix, comme la baisse à la date de détachement du dividende ; ils ne modifient pas les prix envoyés par le fournisseur.

---

## 🔗 Voir aussi

- 📈 **[Graphique interactif](chart.md)** — Marqueurs d'événements sur le graphique
- ✏️ **[Éditeur de données](data-editor.md)** — Gestion manuelle des événements avec import CSV
- 🧮 **[Investissement programmé](../providers/scheduled-investment.md)** — Fournisseur qui génère des événements à partir des calendriers d'intérêts
- 📚 **[Événements d'actif (théorie financière)](../../../financial-theory/instruments/asset-events/index.md)** — Analyse détaillée de chaque type d'événement
- 💸 **[Types de transactions (théorie financière)](../../../financial-theory/instruments/transaction-types/index.md)** — Transactions vs événements
- 🛠️ **[Événements d'actif (développeur)](../../../developer/backend/assets/events/index.md)** — Pour les développeurs : comment les événements sont stockés et actualisés
