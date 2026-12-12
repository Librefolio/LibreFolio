# 💰 Fiscalité et efficacité fiscale

Comprendre la fiscalité est essentiel pour maximiser les rendements d'un investissement à long terme. Cette page couvre les fondements théoriques — **et non les règles propres à une juridiction** — de l'interaction entre les impôts et la croissance d'un portefeuille.

!!! warning "Pas un conseil financier"

    LibreFolio ne fournit pas de conseils fiscaux. Chaque juridiction a des règles différentes concernant les taux d'imposition, les durées de détention, le report des moins-values et les méthodes d'appariement. Consultez un professionnel de la fiscalité qualifié pour votre situation spécifique.

---

## 📊 Plus-values et moins-values

Lorsque vous vendez un actif, la différence entre le prix de vente et le prix d'achat détermine votre **plus-value** ou votre **moins-value** :

$$
\text{Plus-value} = P_{sell} - P_{buy} - \text{Frais}
$$

- **Plus-value** ($> 0$) : vous avez vendu plus cher que vous n'avez acheté → événement imposable dans la plupart des juridictions
- **Moins-value** ($< 0$) : vous avez vendu moins cher que vous n'avez acheté → peut compenser les plus-values futures

### 🔄 Réalisées vs latentes

| Type | Définition | Incidence fiscale |
|------|-----------|------------|
| **Latente** (plus/moins-value papier) | Actif toujours détenu ; la plus/moins-value n'existe que sur le papier | Non imposée (dans la plupart des juridictions) |
| **Réalisée** | Actif vendu ; la plus/moins-value est figée | Déclenche généralement un événement fiscal |

Cette distinction est le fondement du **report d'imposition** — en ne vendant pas, vous reportez indéfiniment l'événement fiscal.

### 📋 Méthodes d'appariement

Lorsque vous avez acheté plusieurs fois le même actif à des prix différents, à quel achat une vente est-elle rattachée ?

| Méthode | Règle | Effet |
|--------|------|--------|
| **FIFO** (First In, First Out) | Les titres les plus anciens sont vendus en premier | Valeur par défaut la plus courante |
| **LIFO** (Last In, First Out) | Les titres les plus récents sont vendus en premier | Peut minimiser/maximiser les plus-values |
| **Prix de revient unitaire (PRU)** | Aucun lot n'est apparié : chaque unité porte le PRU de l'ensemble | Lisse le résultat sur l'ensemble des achats |
| **Identification spécifique** | Vous choisissez le lot à vendre | Optimisation fiscale maximale |

Un petit exemple. Achat de 10 unités à 100 en janvier et de 10 à 120 en mars ; vente de 10 à 130 en juin :

| Méthode | Lot clôturé | Plus-value réalisée | Ce qui reste |
|--------|-----------|----------|------------|
| FIFO | Janvier | $10 \times (130 - 100) = 300$ | 10 à 120 |
| LIFO | Mars | $10 \times (130 - 120) = 100$ | 10 à 100 |
| PRU (110) | aucun | $10 \times (130 - 110) = 200$ | 10 à 110 |

Sur toute la durée de vie d'une position, les méthodes réalisent le même total ; elles se distinguent par le **moment** où la plus-value est réalisée, et donc par l'exercice fiscal dans lequel elle tombe.

!!! info "LibreFolio effectue les appariements en FIFO et en LIFO"

    L'analyse des lots calcule les deux appariements à l'exécution, en une seule requête, et le panneau des lots permet de basculer entre eux (FIFO en premier, sans sauvegarde). L'appariement est calculé à la demande et n'est jamais stocké dans la base de données. Le reste de l'application — le tableau de bord, les pages de courtier — calcule les plus-values réalisées sur le **prix de revient unitaire (PRU)**, qui n'est pas une méthode d'appariement : les lignes de [prix de revient unitaire (PRU)](../technical-analysis/performance-metrics/weighted-average-cost.md) existent à côté des lots. L'identification spécifique (choisir le lot) n'est pas proposée.

### 🇮🇹 Italie : quelle méthode la loi désigne { #italy }

La loi italienne désigne une méthode différente pour chacun de ses deux régimes fiscaux applicables aux personnes physiques :

| Régime | Qui calcule l'impôt | Méthode | Source |
|--------|----------------------|--------|--------|
| **Dichiarativo** (déclaré par le contribuable) | Vous, dans votre déclaration de revenus | **LIFO** : les unités vendues en premier sont celles acquises le plus récemment | Art. 67, paragraphe 1-bis, TUIR (d.P.R. 917/1986), pour les revenus de 2026 ; à compter du 1er janvier 2027, art. 76, paragraphe 2, du nouveau TUIR (d.lgs. 19 juin 2026, n° 117), inchangé sur le fond. L'Agenzia delle Entrate l'appelle «metodo L.I.F.O.» (Risposta n° 204/2023) |
| **Amministrato** (géré par le courtier) | L'intermédiaire, en tant qu'agent de retenue | **Prix de revient unitaire (PRU)** de chaque catégorie homogène : aucun lot n'est apparié | Art. 6, paragraphe 4, d.lgs. 461/1997 ; à compter de 2027, art. 306, paragraphe 5, du nouveau TUIR |

FIFO n'est la méthode d'aucun des deux régimes. Ainsi, pour une personne qui déclare en Italie, la **vue LIFO** du panneau des lots est celle qui s'approche le plus de la loi ; pour une personne relevant du régime géré, le chiffre le plus proche est la plus-value réalisée sur le PRU qu'affichent le tableau de bord et les pages de courtier.

!!! warning "Trois limites de l'appariement de LibreFolio"

    1. **Un lot est daté avec les données dont dispose LibreFolio.** Lorsque tous les courtiers d'un transfert sont inclus dans l'analyse, un lot transféré conserve sa date d'achat et la file d'attente du courtier d'arrivée l'ordonne selon cette date. Vu depuis un seul courtier, les unités arrivent sans date d'achat ; le lot naît donc le jour de son arrivée. Le tableau de bord et la page d'un courtier peuvent par conséquent dater un lot différemment, et clôturer un lot différent, dans l'une ou l'autre méthode.
    2. **La file d'attente est propre à chaque courtier.** Une vente clôt les lots détenus chez le courtier qui vend, en FIFO comme en LIFO. La règle sur le LIFO ne nomme pas le compte : les sources divergent quant à son application, par compte (l'Agenzia, à propos des comptes en devises : «per ciascun conto», Risposta n° 204/2023) ou à l'échelle de l'ensemble des comptes du contribuable (un commentaire dans Il Sole 24 Ore, 8 décembre 2018).
    3. **Le régime géré n'apparie pas les lots.** La loi y utilise le PRU : lisez la plus-value réalisée sur le PRU, et non une vue par lots.

!!! info "Points laissés ouverts par les sources"

    - **ETF et fonds** : une plus-value est un revenu du capital, une moins-value un «reddito diverso» ; la règle de retenue à la source fait référence au PRU de souscription ou d'achat, tandis que la moins-value suit l'art. 67. Dans le régime déclaratif, les guides divergent, et aucun document de l'Agenzia ne tranche.
    - **Crypto-actifs** : le paragraphe 1-bis ne les nomme pas ; le LIFO pour ceux-ci dans le régime déclaratif est une pratique rapportée par des sources secondaires, non le texte de la loi.

    Sources : [Agenzia delle Entrate, Risposta n° 204/2023](https://www.agenziaentrate.gov.it/portale/documents/20143/4988698/Risposta+n.+204_2023.pdf/5189c15d-4fe7-f043-606b-2843bc00df74) ;
    [art. 67 TUIR](https://www.brocardi.it/testo-unico-imposte-redditi/titolo-i/capo-vii/art67.html) ;
    [d.lgs. 117/2026, nouveau TUIR (Gazzetta Ufficiale)](https://www.gazzettaufficiale.it/eli/id/2026/07/03/26G00131/sg) ;
    [art. 6 d.lgs. 461/1997 (Normattiva)](https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:1997-11-21;461~art6).

---

## 🔄 Report des moins-values

La plupart des juridictions vous permettent de **reporter** les moins-values en capital pour compenser les plus-values futures :

$$
\text{Plus-value imposable}_t = \max(0, \text{Plus-values réalisées}_t - \text{Moins-values reportées}_{t-1})
$$

Principaux paramètres qui varient selon la juridiction :

- ⏳ **Durée** : pendant combien de temps les moins-values peuvent être reportées (par exemple, 4 ans en Italie, sans limite en Allemagne, 7 ans aux États-Unis pour certains types)
- 📊 **Portée** : si les moins-values d'une classe d'actifs peuvent compenser les plus-values d'une autre
- 🚫 **Règles sur les ventes à perte suivies de rachat (wash sale)** : restrictions sur le rachat d'un actif vendu dans un court délai afin de déduire la moins-value

---

## ⏳ Avantage du report d'imposition { #tax-deferral-advantage }

L'un des concepts les plus puissants de l'investissement fiscalement efficace est de **reporter** l'événement fiscal aussi longtemps que possible. Les mathématiques favorisent nettement le report :

### 📐 La formule

Comparez deux scénarios sur $n$ années avec un rendement annuel $r$ et un taux d'imposition $\tau$ :

**Scénario A — Imposition annuelle** (par exemple, fonds distributif) :

$$
V_A = P \cdot (1 + r \cdot (1 - \tau))^n
$$

**Scénario B — Imposition en fin de période** (par exemple, fonds capitalisant) :

$$
V_B = P \cdot (1 + r)^n - \tau \cdot [P \cdot (1 + r)^n - P] = P \cdot [(1 + r)^n \cdot (1 - \tau) + \tau]
$$

### 📊 Exemple numérique

Avec $P = 10{,}000$, $r = 7\%$, $\tau = 26\%$, $n = 20$ ans :

| Scénario | Valeur finale | Rendement effectif |
|----------|------------|-----------------|
| Imposition annuelle | 27 458 € | 5,18 % par an |
| Imposition en fin de période | 31 236 € | 5,86 % par an |
| **Avantage du report** | **+3 778 €** | **+0,68 % par an** |

```mermaid
xychart-beta
    title "10 000 € à 7 %, impôt 26 %"
    x-axis "Années" [0, 5, 10, 15, 20, 25, 30]
    y-axis "Valeur finale (€)" 10000 --> 60000
    line [10000, 12873, 16570, 21330, 27458, 35345, 45498]
    line [10000, 12979, 17157, 23017, 31236, 42763, 58931]
```

La ligne supérieure correspond à l'impôt payé à la fin, la ligne inférieure à l'impôt payé chaque année. L'écart est faible pendant une décennie, puis croît plus vite que chacune des deux lignes : sur 30 ans, il dépasse 13 000 € sur le même investissement de 10 000 €.

---

## 📦 Instruments à capitalisation vs à distribution

Cet avantage du report se manifeste directement dans le choix entre véhicules d'investissement capitalisants et distributeurs :

### 📈 Capitalisation (par ex. ETF Acc)

- Les dividendes sont **réinvestis en interne** par le fonds
- **Aucun événement imposable** jusqu'à la vente des parts du fonds
- Plein bénéfice de la [croissance composée](../technical-analysis/synthetic-benchmarks/compound.md) sur le montant avant impôt
- Idéal pour les investisseurs à long terme cherchant une croissance maximale

### 💵 Distribution (par ex. ETF Dist)

- Les dividendes vous sont **versés** périodiquement
- Chaque distribution constitue un **événement imposable** : elle est imposée immédiatement
- Vous recevez des liquidités mais perdez le bénéfice de la croissance composée sur la part imposée
- Utile si vous avez besoin de revenus tirés de vos investissements

### 🔗 Lien avec les modèles de croissance

- La **[croissance linéaire](../technical-analysis/synthetic-benchmarks/linear.md)** approxime le comportement lorsque les dividendes sont reçus mais **non réinvestis** — la croissance est additive
- La **[croissance composée](../technical-analysis/synthetic-benchmarks/compound.md)** représente le cas idéal avec réinvestissement intégral — la croissance est multiplicative et bénéficie le plus du report d'imposition

---

## ⚠️ Considérations propres à chaque juridiction

Chaque pays a son propre cadre fiscal. Principaux paramètres qui varient :

| Paramètre | Exemples |
|-----------|---------|
| **Taux d'imposition des plus-values** | 26 % (Italie), 25 % (Allemagne), 0-20 % (États-Unis, selon la durée de détention) |
| **Avantages liés à la durée de détention** | Certains pays réduisent les taux pour les positions à long terme |
| **Durée de report des moins-values** | 4 ans (Italie), illimitée (Allemagne), 7 ans (États-Unis pour certains types) |
| **Conventions de double imposition** | Affectent les dividendes d'actions étrangères |
| **Abattements fiscaux** | Seuils annuels en dessous desquels les plus-values ne sont pas imposées |
| **Règles propres aux crypto-actifs** | En évolution rapide ; souvent traitées différemment des actifs traditionnels |

!!! abstract "Le rôle de LibreFolio"

    LibreFolio suit vos transactions et calcule les plus-values et moins-values réalisées sur le PRU, ainsi que par lot en FIFO et en LIFO. Il fournit le **socle de données** pour la déclaration fiscale, mais ne génère pas de déclarations fiscales et n'applique pas de règles propres à une juridiction. Exportez vos données de transaction et consultez un professionnel de la fiscalité.

---

## 🔗 Voir aussi

- 📈 **[Rendements et taux de croissance](returns.md)** — Comment mesurer et annualiser les rendements
- 🎯 **[Benchmarks synthétiques](../technical-analysis/synthetic-benchmarks/index.md)** — Visualisation de la croissance linéaire vs composée
- 📅 **[Conventions de décompte des jours](day-count.md)** — Comment les périodes influent sur les calculs
