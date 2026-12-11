# <img src="../../../../../static/scheduled_investment.png" alt=""> Investissement programmé

Le fournisseur d'investissement programmé calcule la valeur d'un actif à partir de son calendrier d'intérêts plutôt qu'en lisant un prix de marché. Utilisez-le pour les comptes d'épargne, les dépôts à terme, les prêts P2P ou de crowdfunding, et les obligations que vous suivez via leurs intérêts courus. Dans la liste **Fournisseur**, il est appelé **Calculateur d'investissement programmé**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="provider-scheduled-investment" alt="La section Fournisseur de la fenêtre de l'actif avec le Calculateur d'investissement programmé et l'échéancier des intérêts d'une obligation"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## 🔍 Ce qu'il propose

- ✅ **Prix actuel** et **historique**, calculés à partir de votre calendrier d'intérêts : aucun site web n'est interrogé, et le même calendrier d'intérêts donne toujours les mêmes valeurs.
- ✅ **Événements** : avec **Générer un coupon**, les versements d'intérêts et un règlement final à l'échéance, ainsi que les événements que vous ajoutez vous-même.
- ❌ **Recherche** et **détails** : non applicables. Il n'y a pas non plus d'identifiant à saisir : LibreFolio en crée un pour vous.

## 📋 Éditeur de calendrier d'intérêts {: #interest-schedule-editor }

Le choix du fournisseur dans **Attribution du fournisseur** ouvre l'éditeur **Calendrier d'intérêts**. Commencez par les paramètres de l'ensemble du calendrier d'intérêts :

- **Valeur initiale** et **Devise** : le montant investi, ou la valeur nominale — par exemple 10 000 EUR.
- **Type d'intérêt** : **Simple** ou **Composé** — voir [Comment la valeur est calculée](#how-value-is-calculated).
- **Décompte des jours** : la manière dont les jours d'une année sont comptés — **ACT/365**, **ACT/360**, **ACT/ACT** ou **30/360**. Voir [Conventions de décompte des jours](../../../financial-theory/fundamentals/day-count.md).

Ajoutez ensuite les périodes avec **Ajouter la première période**, et **Ajouter une période** pour les suivantes :

| Colonne | Ce qu'il faut saisir |
|---|---|
| **Période** | Date de début et date de fin, toutes deux incluses |
| **Taux %** | Le taux annuel en pourcentage : `5.00` signifie 5 % par an |
| **Fréquence** | La fréquence à laquelle les intérêts arrivent à échéance : Quotidienne, Hebdomadaire, Mensuelle, Trimestrielle, Semestrielle ou Annuelle |
| **Générer un coupon** | Cochez cette case pour verser les intérêts courus à chaque date d'échéance |

Les périodes doivent se suivre, sans lacunes ni chevauchements. **Scinder** coupe une période en deux ; cochez des périodes voisines et cliquez sur **Fusionner** dans la barre de la ligne de titre de la section pour les réunir. Le bouton **Fusionner** indique combien de périodes il réunit ; il apparaît à partir de deux périodes et reste désactivé, en expliquant pourquoi, lorsque les périodes cochées ne sont pas voisines. **Supprimer** dans la même barre retire les périodes cochées.

!!! note "Limites d'un calendrier d'intérêts"

    Chaque période doit se situer entre le 1er janvier 1900 et le 31 décembre 2200, et l'ensemble
    du calendrier d'intérêts peut couvrir au maximum 100 ans, avec au plus 1 200 périodes. Les jours de grâce
    des [intérêts de retard](#late-interest) sont eux aussi limités à 100 ans (36 525 jours). Un
    calendrier d'intérêts hors de ces limites est refusé : **Tester la configuration** et le calcul du prix
    (**Recalculer** sur la page de l'actif) signalent des paramètres invalides.

### ⚡ Intérêts de retard {: #late-interest }

Pour un prêt remboursé en retard, activez **⚡ Intérêts de retard** sous les périodes : l'actif continue de croître après la fin de la dernière période. Une ligne de retard apparaît avec son propre **Taux %**, sa **Fréquence** et sa case **Générer un coupon**. Cliquez sur sa période pour définir les jours de grâce, et choisissez **Simple** ou **Composé** (par défaut) à côté de l'interrupteur.

- Pendant les jours de grâce, les intérêts continuent de s'accumuler au taux de la dernière période.
- Ensuite, le taux de retard s'applique.
- Avec la case **Générer un coupon** de la ligne de retard, les intérêts de retard sont versés sous forme d'événement **Intérêt** à
  chacune de ses dates de **Fréquence**.

### 📅 Événements de l'actif

Ajoutez des événements ponctuels avec **Ajouter un événement** : une **Date**, un **Type**, une **Valeur** et des **Notes** facultatives. Chaque événement est pris en compte à partir de sa date.

| Type | Effet sur la valeur |
|---|---|
| **Intérêt** | Un versement d'intérêts que vous avez reçu : la valeur diminue de ce montant |
| **Ajustement de prix** | Une correction à la baisse (négative) ou à la hausse (positive) |
| **Règlement à l'échéance** | Un simple enregistrement : un événement que vous ajoutez vous-même est listé mais ne modifie pas la valeur. Le véritable règlement, qui clôture l'actif et met fin à l'évolution de sa valeur, est généré par LibreFolio lorsque la case **Générer un coupon** est cochée sur la dernière période et que les intérêts de retard sont désactivés |

## 🧮 Comment la valeur est calculée {: #how-value-is-calculated }

LibreFolio parcourt le calendrier d'intérêts jour par jour. Au jour $d$, la valeur est

$$
V(d) = V_0 + I(d) - \sum \text{événements d'intérêts} + \sum \text{ajustements de prix}
$$

où $V_0$ est la **Valeur initiale**, $I(d)$ les intérêts courus à ce jour, et les sommes couvrent les événements jusqu'au jour $d$. Chaque jour ajoute des intérêts au taux annuel de la période $r$ sur $\Delta t$, soit la fraction d'un jour dans l'année selon le **Décompte des jours** (par exemple $1/365$ avec ACT/365) :

- **Simple** — intérêts calculés uniquement sur la valeur initiale : $\Delta I = V_0 \, r \, \Delta t$
- **Composé** — intérêts calculés aussi sur les intérêts déjà courus : $\Delta I = (V_0 + I) \, r \, \Delta t$

Avec **Générer un coupon**, à chaque date d'échéance, le gain $V(d) - V_0$, lorsqu'il est positif, est versé sous forme d'événement d'intérêts : la valeur repart de $V_0$, et $I$ ainsi que les sommes repartent de zéro.

- **Avant la première période**, la valeur est la Valeur initiale.
- **Après la dernière période**, elle reste à son montant final, sauf si les intérêts de retard sont activés. Avec la case **Générer un coupon** cochée sur la dernière période et sans intérêts de retard, le dernier coupon est versé à la date de fin et un événement de règlement à l'échéance clôture l'actif à la valeur restante après ce versement : la Valeur initiale.
- **Le graphique** reçoit un point à chaque date de **Fréquence** : choisissez **Quotidienne** pour une courbe lissée.

??? example "🧮 Un prêt de 10 000 € à 5 %, avec un coupon chaque mois"

    Intérêts simples, ACT/365, une période commençant le 1er janvier, **Fréquence** Mensuelle,
    case **Générer un coupon** cochée. La première date d'échéance est le 1er février, 31 jours plus tard :
    le prêt a rapporté environ 42,47 € ($10\,000 \times 0.05 \times 31/365$). Ce montant est versé sous
    forme d'événement d'intérêts, et la valeur revient à 10 000 € pour croître à nouveau en février.

## 🔗 Voir aussi

- 📅 **[Événements de l'actif](../detail/events.md)** — Comment les événements s'affichent sur le graphique de l'actif
- 🛠️ **Pour les développeurs : [Fournisseur d'investissement programmé](../../../developer/backend/assets/provider_scheduled_investment.md)** — Moteur, événements et mise en cache
