# 📈 Intérêts

Un événement d’**intérêts** représente un paiement périodique d’intérêts provenant d’un instrument de dette, d’un titre à revenu fixe ou d’un accord de prêt.

---

## 📖 Définition

Les intérêts représentent le coût de l’emprunt d’argent, payé par l’émetteur (emprunteur) au détenteur (prêteur). Pour les investisseurs, les paiements d’intérêts constituent un revenu provenant de la détention d’obligations, de billets, de dépôts à terme ou de prêts entre particuliers.

Contrairement aux dividendes (qui dépendent des bénéfices de l’entreprise), les paiements d’intérêts sont **contractuellement obligatoires** — l’émetteur doit verser le taux convenu quelles que soient les performances financières.

**Calendriers d’intérêts usuels :**

| Fréquence | Instruments typiques |
|-----------|-------------------|
| Mensuel | Comptes d’épargne, prêts P2P |
| Trimestriel | Obligations d’entreprise, certaines obligations d’État |
| Semestriel | Obligations du Trésor américain, de nombreuses obligations d’État européennes |
| Annuel | Certaines obligations d’entreprise, dépôts à terme |
| À l’échéance | Obligations à coupon zéro, certificats de dépôt |

---

## 🧮 Formules d’intérêts

??? example "📏 Intérêt simple"

    Intérêts calculés uniquement sur le capital initial — sans capitalisation :

    $$
    I = P \times r \times t
    $$

    Où :

    - $P$ = capital (investissement initial)
    - $r$ = taux d’intérêt annuel (par ex. 0,04 pour 4 %)
    - $t$ = durée en années

    Utilisé pour : les prêts à court terme, certains comptes d’épargne, les bons du Trésor.

??? example "📈 Intérêts composés"

    Intérêts calculés sur le capital **plus** les intérêts précédemment accumulés :

    $$
    A = P \times \left(1 + \frac{r}{n}\right)^{n \times t}
    $$

    Où :

    - $A$ = montant final (capital + intérêts)
    - $P$ = capital
    - $r$ = taux d’intérêt annuel
    - $n$ = fréquence de capitalisation par an (12 = mensuelle, 4 = trimestrielle, 1 = annuelle)
    - $t$ = durée en années

    Les intérêts gagnés sont : $I = A - P$

    Utilisé pour : la plupart des obligations, les comptes d’épargne avec réinvestissement, les plateformes P2P.

---

## 📉 Impact sur le prix de marché

Pour les **obligations à coupons**, les paiements d’intérêts provoquent une réinitialisation périodique de la composante **intérêts courus** :

1. Entre deux dates de coupon, le « prix sale » de l’obligation (prix propre + intérêts courus) augmente progressivement
2. À la date de paiement du coupon, les intérêts courus sont réinitialisés à zéro
3. Le prix propre peut légèrement baisser autour de la date ex-coupon

??? example "Cycle de coupon d’une obligation"

    Une obligation d’une valeur nominale de 1 000 € verse un coupon annuel de 4 % semestriellement (20 € tous les 6 mois).

    - **Veille du coupon** : Prix propre 980 €, intérêts courus 20 € → Prix sale 1 000 €
    - **Date du coupon** : les intérêts courus sont réinitialisés à 0 €, l’investisseur reçoit 20 € en liquidités
    - **Lendemain du coupon** : Prix propre 980 €, intérêts courus ≈ 0,11 € → Prix sale 980,11 €

Pour les actifs **Investissement programmé** dans LibreFolio, les événements d’intérêts modifient directement le prix calculé. Depuis le dernier coupon payé (ou depuis le début, lorsqu’aucun n’a été payé) :

$$
\text{prix}(d) = V_0 + I_{accrued}(d) - \sum_{k} C_k
$$

Où :

- $V_0$ = valeur initiale de l’investissement
- $I_{accrued}(d)$ = intérêts courus jusqu’à la date $d$
- $\sum_k C_k$ = somme des événements `INTEREST` manuels (paiements que vous enregistrez) datés jusqu’à $d$

Un coupon généré automatiquement (une période avec `generate_interest`) n’est pas un terme de cette somme : il réinitialise les intérêts courus et les ajustements manuels, et le jour suivant, le calcul repart de $V_0$. Les événements manuels `PRICE_ADJUSTMENT` s’ajoutent à la même valeur cumulée (voir [Ajustement de prix](price-adjustment.md)).

---

## 📊 Indicateurs de rendement

??? example "📐 Rendement courant"

    La mesure de rendement la plus simple — le revenu annuel rapporté au prix actuel :

    $$
    \text{Rendement courant} = \frac{\text{Coupon annuel}}{\text{Prix de marché actuel}} \times 100
    $$

    Où :

    - **Coupon annuel** = total des paiements de coupons par an (par ex. 40 € pour une obligation à 4 % d’une valeur nominale de 1 000 €)
    - **Prix de marché actuel** = ce que vous paieriez pour acheter l’obligation aujourd’hui

    Limite : ignore la plus-value ou la moins-value en capital si l’obligation est détenue jusqu’à l’échéance.

??? example "📐 Rendement à l’échéance (YTM)"

    Le rendement total attendu si l’obligation est détenue jusqu’à l’échéance, en tenant compte de **tous** les flux de trésorerie : paiements de coupons, remboursement de la valeur nominale et différence entre le prix d’achat et la valeur nominale.

    Le YTM est le taux $y$ qui vérifie :

    $$
    P = \sum_{t=1}^{T} \frac{C}{(1+y)^t} + \frac{F}{(1+y)^T}
    $$

    Où :

    - $P$ = prix de marché actuel
    - $C$ = paiement de coupon par période
    - $F$ = valeur nominale (remboursée à l’échéance)
    - $T$ = nombre de périodes jusqu’à l’échéance
    - $y$ = rendement à l’échéance (par période)

    Le YTM doit être résolu numériquement (il n’existe pas de solution sous forme fermée).

---

## 🧮 Comment LibreFolio gère les intérêts

Dans LibreFolio, un événement `INTEREST` (et la transaction de portefeuille correspondante) est enregistré avec :

- **Date** : la date de paiement des intérêts
- **Montant** : le montant en liquidités reçu
- **Devise** : la devise du paiement

### La différence comptable : intérêts vs dividendes
Il est crucial de distinguer une transaction d’**intérêts** d’une transaction de **dividende** au niveau de la base de données :

1. **Intérêts (basés sur la dette/le rendement)** : un paiement d’intérêts représente un rendement sur une dette ou des dépôts en liquidités (par ex. comptes d’épargne bancaires, prêts P2P ou coupons obligataires). Dans le suivi de portefeuille en partie double, ils représentent des entrées de liquidités (`cash.amount > 0`) où l’actif sous-jacent est facultatif. La transaction en base de données exige `quantity = 0`, car aucune unité de l’actif n’est échangée lors d’un paiement d’intérêts en liquidités.
2. **Dividendes (basés sur les actions)** : un dividende est une distribution de bénéfices versée aux actionnaires. Il exige strictement l’existence d’un actif sous-jacent de type action (l’actif est obligatoire), et le versement dépend directement du nombre d’actions détenues à la date ex-dividende. Tout comme les intérêts, les dividendes sont de purs mouvements de liquidités (`quantity = 0`).

Pour les actifs du fournisseur **Investissement programmé**, les intérêts courus déterminent directement le calcul du prix. Un événement `INTEREST` n’est généré automatiquement que pour les périodes configurées avec `generate_interest` activé : à chaque date d’échéance d’une telle période, l’événement porte les intérêts courus (la valeur au-dessus du capital, uniquement lorsqu’elle est positive), puis la valeur est réinitialisée au capital et l’accumulation des intérêts reprend. Sans cet indicateur, aucun événement `INTEREST` n’est émis et l’accumulation des intérêts augmente simplement la valeur. Pour les obligations évaluées au prix du marché, les événements d’intérêts servent de repères informatifs.

---

## 🔗 Liens associés

- 📅 **[Vue d’ensemble des événements d’actif](index.md)** — Tous les types d’événements
- 📆 **[Conventions de décompte des jours](../../fundamentals/day-count.md)** — Comment les périodes d’accumulation des intérêts sont calculées
- 🏁 **[Règlement à l’échéance](maturity-settlement.md)** — Remboursement final du capital à l’échéance de l’obligation
- 📈 **[Rendements et taux de croissance](../../fundamentals/returns.md)** — Mesurer le rendement total
