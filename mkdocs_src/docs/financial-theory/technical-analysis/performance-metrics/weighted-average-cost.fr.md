# 📊 Prix de revient unitaire (PRU)

## 💡 Qu'est-ce que le PRU ?

Le **prix de revient unitaire** (PRU) est le coût unitaire moyen d'un actif dans un portefeuille, pondéré par la quantité acquise à chaque prix.

Il répond à la question : _« En moyenne, combien ai-je payé par unité pour cet actif ? »_

!!! info "Autres noms"

    - **PMC** — Prezzo Medio di Carico (Italie)
    - **ACB** — Adjusted Cost Base, ou prix de base rajusté (Canada), Average Cost Basis (États-Unis)
    - **CMP** — Coût Moyen Pondéré (France)

## 🧮 Formule

Le PRU est calculé **de manière itérative** à mesure que chaque transaction est traitée chronologiquement :

$$
PRU_{new} = \frac{PRU_{current} \times Q_{pool} + Cost_{unit} \times Q_{tx}}{Q_{pool} + Q_{tx}}
$$

Où :

- $PRU_{current}$ = prix de revient unitaire actuel avant cette transaction
- $Q_{pool}$ = quantité totale détenue dans le pool avant cette transaction
- $Cost_{unit}$ = coût d'acquisition unitaire de la nouvelle transaction — ce qui a été réellement payé, dans la devise dans laquelle le PRU est tenu, converti au taux de la date propre à la transaction (voir [Gestion multidevise](#multi-currency-handling))
- $Q_{tx}$ = quantité ajoutée par la nouvelle transaction

De manière équivalente, LibreFolio conserve le coût total du pool $C_{pool}$ à côté de sa quantité, avec $PRU = C_{pool} / Q_{pool}$ : une acquisition ajoute son coût, une réduction de $q$ unités retire $C_{pool} \cdot q / Q_{pool}$.

## ⚙️ Comment LibreFolio calcule le PRU

LibreFolio utilise un **algorithme itératif prenant en compte l'inventaire** qui traite toutes les transactions éligibles pour une paire (courtier, actif) donnée par ordre chronologique. Le même algorithme sert chaque écran qui affiche un coût moyen : le tableau de bord, le tableau des positions, l'analyse des lots et l'aperçu de transaction.

### 🏷️ Effets des transactions

Chaque transaction contribue au calcul du PRU de l'une des manières suivantes :

| Effet | Condition | Impact sur le PRU |
|--------|-----------|---------------|
| **Pondéré** | `qty > 0` avec un coût connu supérieur à zéro | Le PRU évolue vers le coût d'acquisition de la nouvelle transaction |
| **Quantité réduite** | `qty < 0` | Sorties au PRU actuel — PRU inchangé, le pool diminue |
| **Dilution** | `qty > 0` à coût nul | Le pool augmente, le numérateur reste inchangé → le PRU **diminue** |
| **Division** | Ajustement lié à un événement de division | Quantité redimensionnée, coût total inchangé → PRU divisé par le ratio de division |
| **Coût inconnu** | `qty > 0` sans coût connu : un transfert ou un ajustement sans substitution du coût de base | Le pool augmente sans coût — le PRU est **incomplet** (voir [Substitution du coût de base](#cost-basis-override)) |

### 📅 Ordre des transactions le même jour

Lorsque plusieurs transactions ont lieu à la même date :

1. **Ajouts en premier** (qty > 0) — traités avant les réductions
2. **Réductions ensuite** (qty < 0) — garantit que le pool ne devienne pas temporairement négatif

### 🔻 Épuisement du pool

- Lorsque la quantité atteint 0, la dernière réduction emporte **tout** le coût restant, de sorte que le coût total est conservé exactement ; le pool repart de zéro, et un achat ultérieur ouvre un nouveau pool complet
- Les unités vendues au-delà de celles détenues ouvrent une **position à découvert** : la quantité et le coût deviennent négatifs, et le coût est ce que cette vente a rapporté. Un achat ultérieur solde d'abord le découvert, et seules les unités restantes entrent dans le pool

## 📝 Exemples pratiques

??? example "Exemple 1 : Deux achats — le PRU augmente"

    | Date | Type | Qté | Coût unitaire | Qté du pool | PRU |
    |------|------|-----|-----------|----------|-----|
    | 1 avr. | ACHAT | 10 | $150 | 10 | $150.00 |
    | 15 avr. | ACHAT | 5 | $180 | 15 | $160.00 |

    $$
    PRU = \frac{150 \times 10 + 180 \times 5}{10 + 5} = \frac{2400}{15} = 160.00
    $$

    Le second achat à un prix plus élevé **fait monter le PRU**.

??? example "Exemple 2 : Achat puis vente — le PRU reste inchangé"

    | Date | Type | Qté | Coût unitaire | Qté du pool | PRU |
    |------|------|-----|-----------|----------|-----|
    | 1 avr. | ACHAT | 10 | $150 | 10 | $150.00 |
    | 15 avr. | VENTE | -5 | (au PRU) | 5 | $150.00 |

    La VENTE retire des unités au PRU actuel ($150). Le PRU reste **inchangé** — seul le pool diminue.

??? example "Exemple 3 : Acquisition à coût nul — dilution"

    | Date | Type | Qté | Coût unitaire | Qté du pool | PRU |
    |------|------|-----|-----------|----------|-----|
    | 1 avr. | ACHAT | 10 | $150 | 10 | $150.00 |
    | 1 mai | AJUSTEMENT | +5 | $0 | 15 | $100.00 |

    $$
    PRU = \frac{150 \times 10 + 0 \times 5}{10 + 5} = \frac{1500}{15} = 100.00
    $$

    Le PRU est **dilué** parce que 5 unités sont entrées à coût nul : un ajustement dont la substitution du coût de base est nulle, un ajout gratuit enregistré manuellement. Un airdrop n'entre pas dans ce cas : il s'agit d'une [récompense](../../instruments/transaction-types/reward.md), valorisée à la réception.

    Une division 3 pour 2 liée à son événement de division atteint les mêmes 100,00 $ sans aucune acquisition : le pool conserve ses 1 500 $ et le répartit sur 15 unités.

## 🔄 Substitution du coût de base {: #cost-basis-override }

Pour les transferts et les ajustements, LibreFolio prend en charge une **substitution du coût de base** : un coût unitaire, dans une devise de votre choix, qui représente le coût historique des unités entrantes. Un transfert ou un ajustement qui ajoute de la quantité en a besoin : le formulaire de transaction l'exige.

Une [récompense](../../instruments/transaction-types/reward.md) (revenu en nature, tel que du staking ou un airdrop) porte toujours un coût de base déclaré, sa valeur à la réception. Elle entre dans le PRU comme une acquisition pondérée normale à ce coût et ne peut pas utiliser le mode Auto.

**Lorsqu'elle est définie (mode manuel) :**

- La transaction entre dans le calcul du PRU comme une acquisition pondérée normale coûtant $\text{substitution} \times Q_{tx}$, convertie à la date de la transaction comme tout achat
- Cela préserve la continuité des coûts entre courtiers (par exemple, lors d'un transfert du courtier A vers le courtier B)
- Une substitution à **zéro** est une acquisition gratuite : la dilution de l'exemple 3

**Lorsqu'elle est absente :**

- Le coût de ces unités est **inconnu**, et non nul : elles entrent dans le pool sans aucun coût, et le PRU reste incomplet jusqu'à la clôture de la position
- Le tableau de bord affiche le coût moyen et le P&L latent de cette position comme indisponibles et signale l'absence de coût de base ; l'aperçu de transaction compte les unités à zéro (dilution)

**Lorsque le mode auto est activé (`cost_basis_mode = "auto"`) :**

- LibreFolio calcule le PRU de la position source — pour un transfert, la position du courtier émetteur au moment où les unités sont sorties (la date du transfert sortant), avant la jambe sortante ; pour un ajustement, la position elle-même à la date de la transaction, sans cette transaction — et l'enregistre comme substitution
- À partir de là, la transaction est une acquisition pondérée ordinaire à ce coût unitaire. Pour un ajustement sur la même position, le PRU reste donc algébriquement inchangé, dans la devise dans laquelle il a été calculé :

$$
PRU_{new} = \frac{PRU \times Q_{pool} + PRU \times Q_{tx}}{Q_{pool} + Q_{tx}} = PRU
$$

!!! tip "Le mode Auto dans l'interface"

    Dans le formulaire de transaction, l'interrupteur **Auto** calcule la valeur lorsque vous validez : l'aperçu affiche le PRU suggéré et les transactions dont il provient, chacune avec son effet.

??? example "Exemple 4 : Transfert en mode Auto — le coût suit les unités"

    Le courtier A détient le pool de l'exemple 1 et envoie 3 unités au courtier B, qui n'en détenait aucune :

    | Courtier | Date | Type | Qté | Coût unitaire | Qté du pool | PRU |
    |--------|------|------|-----|-----------|----------|-----|
    | A | 1 avr. | ACHAT | 10 | $150 | 10 | $150.00 |
    | A | 15 avr. | ACHAT | 5 | $180 | 15 | $160.00 |
    | A | 1 mai | TRANSFERT sortant | −3 | (au PRU) | 12 | $160.00 |
    | B | 1 mai | TRANSFERT entrant (auto) | +3 | $160 (PRU de A) | 3 | $160.00 |

    En **mode auto**, le côté récepteur reprend le PRU de l'émetteur comme substitution du coût de base : le courtier B démarre à la moyenne du courtier A, et les $480 de coût se déplacent avec les 3 unités.

## 🌍 Gestion multidevise {: #multi-currency-handling }

Le PRU est tenu dans une seule devise, la **devise cible** $T$, et chaque acquisition y entre à son **coût historique** : le montant réellement payé, converti au taux de la date propre à l'acquisition $d_i$ :

$$
c_i^{T} = P_i \cdot \mathrm{fx}\bigl(\mathrm{ccy}(P_i),\, T,\, d_i\bigr), \qquad \mathrm{fx}(T, T, d) = 1
$$

Ici, $P_i$ est le montant payé en numéraire pour un ACHAT, dans sa devise de paiement, ou $\text{substitution} \times Q_{tx}$ dans la devise de la substitution pour un transfert ou un ajustement. Un montant déjà en $T$ n'a besoin d'aucun taux ; sinon, lorsque la date exacte n'a pas de taux, le taux le plus récent qui la précède est utilisé.

Le coût de base d'une position est alors

$$
\mathrm{CB}(a,b,t) = q(a,b,t) \times \mathrm{PRU}^{T}(a,b,t)
$$

avec **aucun taux de change à $t$** : c'est ce qui a été payé, et cela ne bouge pas lorsque les taux de change évoluent.

Pour un actif libellé dans une autre devise, l'effet du taux de change se trouve donc dans la plus ou moins-value latente — valeur de marché au taux du jour moins coût historique — que le tableau de bord isole ([P&L période](portfolio-engine/period-pnl/by-currency.md#unrealized-change-by-currency)).

La devise cible dépend de l'endroit où le PRU est affiché :

| Où | Devise cible $T$ |
|-------|---------------------|
| Tableau de bord, tableau des positions, ventes réalisées, rendement sur coût | La devise d'affichage (du rapport) |
| Lignes de PRU de l'analyse des lots | La devise de l'analyse |
| Aperçu de transaction, coût de base automatique | La devise choisie dans l'aperçu, sinon la devise de la **dernière acquisition** |
| Planificateur PAC | La devise du planificateur |

La devise de la dernière acquisition est la devise payée par la transaction la plus récente qui a ajouté de la quantité — une règle déterministe ; en cas d'égalité, la première enregistrée l'emporte. Une division, ou une acquisition à coût inconnu, revient à la devise propre à l'actif.

??? example "Exemple 5 : Un actif en dollars acheté en euros, devise d'affichage EUR"

    | Date | Type | Qté | Payé | Taux USD→EUR | Coût en EUR |
    |------|------|-----|------|--------------|-------------|
    | 1 avr. | ACHAT | 10 | €400 | — (payé en EUR) | €400.00 |
    | 1 mai | ACHAT | 5 | 300 USD | 0.90 | €270.00 |

    $$
    PRU^{EUR} = \frac{400 + 270}{10 + 5} = \frac{670}{15} \approx 44.67 \text{ EUR}
    $$

    Le premier achat n'a besoin d'aucun taux : son coût est exactement les €400 payés. Le coût de base de la position reste à €670 quelles que soient les variations ultérieures du dollar ; un dollar plus faible fait baisser la valeur de marché en euros et apparaît comme une moins-value latente.

!!! warning "Disponibilité des taux de change"

    Lorsqu'aucun taux n'existe à la date d'une acquisition ou avant celle-ci, LibreFolio ne compte jamais ce coût comme zéro. Les unités entrent dans le pool sans leur coût et le PRU est marqué comme incomplet :

    - l'aperçu de transaction n'affiche aucun PRU et liste la paire FX manquante avec ses dates ;
    - le tableau de bord affiche le coût moyen et le P&L latent de la position comme indisponibles ;
    - l'analyse des lots exclut ces jours de ses lignes de PRU.

    L'interface signale les paires FX manquantes et propose des actions rapides pour les ajouter ou les synchroniser.

## 🎯 Où le PRU est utilisé dans LibreFolio

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-wac-chart" alt="Graphique PRU / Prix du marché — une bulle par lot, colorée selon le courtier d'ouverture, dimensionnée selon la valeur d'ouverture, tracée par rapport à la ligne du prix du marché">
</div>

Le panneau des lots trace le PRU de chaque courtier, et de tous les courtiers ensemble, par rapport à la ligne du prix du marché, avec une bulle par lot : le coût moyen et les lots qu'il fusionne, sur un seul graphique.

- **Coût de base** : $\text{CB}(a,b,t) = q(a,b,t) \times \text{PRU}^{T}(a,b,t)$, historique, sans conversion à $t$
- **P&L réalisé sur une VENTE** : $\text{realized} = P_{\text{sell}} - q_{\text{sold}} \times \text{PRU}^{T}_{\text{pre-sell}}$, avec le produit $P_{\text{sell}}$ converti à la date de la vente et les unités vendues sortant à leur coût historique
    - Un ajustement sortant se réalise de la même manière avec un produit nul, puisqu'il n'a pas de valeur : moins le coût historique de ses unités ([Ajustements sortants](../../instruments/transaction-types/adjustment.md#outgoing-adjustments))
- **Décomposition du pool de trésorerie** : la VENTE renvoie $C = q_{\text{sold}} \times \text{PRU}^{T}_{\text{pre-sell}}$ au pool de capital
- **Rendement sur coût** : le prix d'achat moyen du dénominateur du [rendement sur coût](portfolio-engine/yield-on-cost.md)
- **Formulaire de transfert** : suggère automatiquement le cost_basis_override du côté récepteur à partir du PRU de la position émettrice

!!! warning "Le PRU n'est jamais un prix"

    Le PRU est une construction comptable destinée au coût de base. La valeur de marché utilise les paliers unifiés du résolveur : `MARKET → TRADE_AVG → CARRIED → MISSING`, exposés aux lignes de portefeuille sous la forme `MARKET_PRICE` ou `LAST_TRADE_PRICE` ([Résolution des prix](portfolio-engine/price-resolution.md)).

    Seule une position dont l'actif n'a aucune valorisation — aucune cotation, aucun ACHAT ni VENTE, aucune [estimation de coût de transfert](portfolio-engine/price-resolution.md#transfer-cost-estimate) pour l'instant — est comptée à son coût de base $q \times \text{PRU}^{T}$, comme une estimation déclarée sans prix ni P&L latent (`ESTIMATED_AT_COST`), ou laissée non valorisée (`MISSING`) lorsque ce coût est incomplet.

## ⚙️ Implémentation : portée au niveau de la position

Le PRU est maintenu **par position** $(a, b)$ — c'est-à-dire par paire (actif, courtier). Le même actif détenu chez deux courtiers a deux pools de PRU indépendants.

$$
\text{PRU}(a, b_1, t) \neq \text{PRU}(a, b_2, t) \quad \text{en général}
$$

Le coût moyen de chaque position dans un rapport est calculé **une fois, avant le rejeu quotidien**, avec toutes les conversions nécessaires regroupées dans une seule requête au service FX ; le rejeu quotidien suit ensuite le pool de chaque position étape par étape au lieu de le recalculer, et ne convertit jamais un coût lui-même.

### 📅 Ordre des transactions le même jour

Pour une même date, **les ajouts sont traités avant les réductions** :

$$
\text{ACHAT}_1, \text{ACHAT}_2, \ldots \quad \text{puis} \quad \text{VENTE}_1, \text{VENTE}_2, \ldots
$$

Cela évite les quantités négatives temporaires et garantit que la VENTE lit toujours le PRU correct qui inclut les ACHATS du même jour.

## 🔗 Voir aussi

- 🔬 **[Analyse des lots FIFO](fifo-engine/fifo-lot-analysis/index.md)** — Complément par lot : suit chaque lot d'acquisition individuellement au lieu de les fondre dans une moyenne unique
- 🔁 **[Achat et vente](../../instruments/transaction-types/buy-sell.md)** — Transactions qui alimentent le pool de PRU
- 📈 **[NAV / Valeur nette](portfolio-engine/nav.md)** — En quoi la valeur comptable basée sur le PRU diffère de la NAV au prix de marché
- 📖 **[Valeur comptable](portfolio-engine/book-value.md)** — Coût de base ouvert : la somme des coûts historiques
- ⚖️ **[PRU et coût de base (manuel du développeur)](../../../developer/backend/transactions/wac/index.md)** — L'implémentation unique du coût moyen et ses appelants
