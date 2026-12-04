# 💰 Dividende

Un **dividende** est une distribution en espèces versée par une entreprise (ou un fonds) à ses actionnaires, représentant une part des bénéfices de l'entreprise.

---

## 📖 Définition

Les dividendes sont des paiements périodiques effectués à partir des bénéfices d'une entreprise au profit de ses actionnaires. Ils sont généralement versés trimestriellement (courant aux États-Unis) ou semestriellement/annuellement (courant en Europe). Les ETF distribuent également les dividendes collectés auprès de leurs positions sous-jacentes.

**Dates clés** dans le cycle de vie du dividende :

| Date | Signification |
|------|---------|
| **Date&nbsp;de déclaration** | Le conseil d'administration annonce le montant et les dates du dividende |
| **Date&nbsp;ex-dividende** | Premier jour de cotation où les acheteurs ne reçoivent PAS le dividende. Le cours de l'action baisse généralement du montant du dividende à l'ouverture du marché. |
| **Date&nbsp;d'enregistrement** | La société vérifie qui détient des actions (généralement 1 à 2 jours après la date ex-dividende) |
| **Date&nbsp;de paiement** | Les liquidités sont créditées sur les comptes des actionnaires |

---

## 📉 Impact sur le prix de marché

À la **date ex-dividende**, le cours de l'action baisse théoriquement du **montant exact du dividende**. En effet, les nouveaux acheteurs à cette date ne recevront pas le paiement à venir.

!!! example "Exemple"

    **Apple (AAPL)** se négocie à 180,00 $. Un dividende trimestriel de 0,25 $ est détaché.

    - **Avant la clôture de la veille de la date ex-dividende** : 180,00 $
    - **Ouverture à la date ex-dividende** (théorique) : 179,75 $
    - **Écart** : −0,25 $ (= montant du dividende)

    En pratique, les forces du marché peuvent entraîner un prix d'ouverture réel différent, mais la bourse **ajuste le prix de référence** à la baisse d'exactement 0,25 $.

---

## 📊 Effet sur le rendement total

Bien que le cours baisse du montant du dividende, le **rendement total** (variation du cours + dividendes reçus) reste neutre au moment du paiement. Avec le temps, les dividendes réinvestis produisent un effet cumulatif significatif.

$$
\text{Rendement total} = \frac{P_{\text{final}} - P_{\text{initial}} + \sum D_i}{P_{\text{initial}}}
$$

Où $D_i$ représente chaque paiement de dividende reçu pendant la période de détention.

---

## 🔢 Rendement du dividende

Le **rendement du dividende** exprime le dividende annuel en pourcentage du cours actuel de l'action :

$$
\text{Rendement du dividende} = \frac{\text{Dividendes annuels par action}}{\text{Cours actuel par action}} \times 100\%
$$

!!! tip "Plages typiques"

    - Actions de croissance : 0–1 %
    - Entreprises matures : 2–4 %
    - Rendement élevé / REITs : 4–8 %+

---

## 🧮 Comment LibreFolio gère les dividendes

LibreFolio conserve deux enregistrements liés pour un dividende :

- **L'événement d'actif `DIVIDEND`** (ce que l'actif a payé) : **Date** (la date de l'événement, normalement la date ex-dividende), **Valeur** = le paiement en espèces par action, dans sa **devise** de paiement (par exemple USD, EUR).
- **La transaction de portefeuille `DIVIDEND`** (ce que vous avez reçu) : **Date** = la date de transaction (le jour où l'opération a été effectuée), **Montant en espèces** = le total reçu (toujours positif), dans la devise du paiement, et `quantity = 0`. Elle nécessite un actif.

Une transaction peut être liée à l'événement d'actif via `asset_event_id`. Le lien n'est jamais établi automatiquement : une transaction et un événement correspondent lorsqu'ils ont le même actif et la même date, et la liste de rapprochement des événements affiche les transactions non liées avec leurs événements candidats.

### La différence comptable : dividende vs intérêt
Il est crucial de distinguer une transaction de type **Dividende** d'une transaction de type **Intérêt** au niveau de la base de données :

1. **Dividende (basé sur les actions)** : Dans le suivi de portefeuille en partie double, un dividende représente une entrée de liquidités (`cash.amount > 0`) générée par la détention d'actions d'un actif spécifique de type actions. Le nombre d'actions détenues à la date ex-dividende est constant — aucune nouvelle action n'est ajoutée ni retirée lors de ce paiement en espèces. Ainsi, la transaction en base de données exige `quantity = 0` pour éviter un double comptage ou une inflation de votre solde d'actions. Le nombre d'actions ayant généré le paiement n'est pas stocké : un importateur qui trouve une quantité non nulle sur une ligne de dividende rejette cette quantité et génère un avertissement. La description ne contient que des notes en texte libre.
2. **Intérêt (basé sur la dette/le rendement)** : Un paiement d'intérêts représente un rendement sur une dette ou des dépôts en espèces (par exemple, comptes d'épargne ou coupons obligataires). Contrairement aux dividendes, les intérêts n'exigent pas strictement l'existence d'un actif sous-jacent de type actions (l'actif est facultatif).

Pour les **actifs valorisés au marché** (Yahoo Finance, justETF), les événements de dividende sont informatifs — ils expliquent l'écart de prix à la date ex-dividende mais ne modifient pas le prix récupéré. Pour les actifs de type **Investissement programmé**, le rôle équivalent est joué par les **événements d'intérêt (coupon)**, que le moteur génère automatiquement à chaque date d'échéance et qui font partie intégrante du modèle de prix ; le fournisseur d'investissement programmé ne génère jamais d'événements de dividende.

---

## 🔗 Voir aussi

- 📅 **[Vue d'ensemble des événements d'actif](index.md)** — Tous les types d'événements
- 💸 **[Types de transactions](../transaction-types/index.md)** — Comment les dividendes apparaissent dans les transactions de portefeuille
- 📈 **[Rendements et taux de croissance](../../fundamentals/returns.md)** — Rendement total, dividendes inclus
