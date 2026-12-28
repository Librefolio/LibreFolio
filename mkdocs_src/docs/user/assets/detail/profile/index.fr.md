# 👤 Profil

L'onglet **Profil** de la page d'un actif, entre **Vue d'ensemble** et **Risque et scénarios**, vous dit *ce qu'est l'actif* :
où il investit, ce qu'il coûte, ce qu'il rapporte, qui l'émet. Cette page explique d'où viennent ces données — les
**enrichisseurs** de l'actif — quand elles sont lues, et comment les corriger ou consulter leur historique.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-classification" alt="L'onglet Profil d'un actif : sa distribution sectorielle et géographique" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧾 Ce que contient le profil {: #what-the-profile-holds }

Le profil regroupe les données descriptives de l'actif, par opposition à ses prix :

- **Classification** — la **Répartition sectorielle** et la **Répartition géographique** (voir
  [Classification](../classification.md)).
- **Description** — un court texte sur l'actif.
- **Chiffres clés** — le **Frais annuels (TER)**, la **Retenue à la source étrangère**, la **Taille du fonds**, la **Capitalisation
  boursière**, le **Rendement brut**, la **Duration modifiée**, le **Coupon annuel** et l'**Échéance**.
- **Détails**, par groupe :
    - **Le fonds** — société de gestion, indice répliqué, réplication, affectation des revenus (capitalisant ou
      distribuant), domicile, devise du fonds, date de lancement, frais de gestion ;
    - **La société** — secteur, secteur d'activité, pays de l'émetteur, site web, ainsi que le chiffre d'affaires et le résultat
      net du dernier exercice, avec l'année correspondante juste à côté (par exemple *78 057 000 000 € (exercice 2025)*) ;
    - **La cryptomonnaie** — date de lancement (le jour du premier bloc), site web, catégories ; uniquement sur une
      cryptomonnaie (voir la note ci-dessous) ;
    - **Identité** — forme juridique et type d'émetteur, à côté de l'ISIN, du ticker et des autres identifiants de l'actif (les identifiants libres, sans type, forment une seule rangée de puces) ;
    - **L'obligation** — coupon par période, fréquence et type de coupon, base de calcul des jours, rendement net, intérêts
      courus, émetteur, lot minimum, date de jouissance, prime de fidélité, calendrier des coupons, conditions
      de remboursement.

!!! info "🪙 La cryptomonnaie"

    Sur une cryptomonnaie, on voit **La cryptomonnaie** et **Identité** ; **Le fonds**, **La société** et **L'obligation**
    ne la concernent pas et n'y apparaissent que s'ils contiennent une valeur enregistrée. Pour tout autre actif, c'est
    l'inverse : **La cryptomonnaie** n'est pas affichée, sauf si une valeur la concernant est déjà enregistrée sur cet
    actif, et cette valeur reste visible.

Chaque élément possède sa propre **icône**, identique partout où l'élément est nommé : les cartes, les détails, la fenêtre
**Données du profil**, les dernières modifications et l'historique.

Chaque élément possède un **historique**. Une valeur est valable à partir d'un jour donné jusqu'à ce qu'une autre la remplace,
et LibreFolio garde la trace de qui l'a fournie : une source, ou une personne qui l'a saisie à la main. Une nouvelle valeur
n'est enregistrée que si elle diffère de la valeur actuelle ; l'historique montre donc de vrais changements, et non chaque
lecture.

Le profil alimente aussi d'autres parties de LibreFolio : les graphiques d'allocation du tableau de bord, l'onglet
**Risque et scénarios** ([page de détail d'un actif](../index.md)) (la duration modifiée d'une obligation, par exemple) et l'export IA.

---

## 🗂️ L'onglet Profil {: #profile-tab }

De haut en bas :

1. **[Classification](../classification.md)** — la distribution sectorielle et géographique.
2. **Description**.
3. **Données** — une carte par chiffre clé. Le coût annuel, la taille du fonds, la capitalisation boursière, le rendement
   brut, la duration modifiée et le coupon annuel tracent en plus un petit graphique de leurs valeurs sur la période.
4. **Détails** — les groupes listés [ci-dessus](#what-the-profile-holds).
5. **[Coupons](#coupons)**, sur une obligation seulement : quand elle paie, et combien.
6. **Dernières modifications** — un panneau, replié au départ ([ci-dessous](changes.md#latest-changes)).
7. **Enrichisseurs de l'actif** — les enrichisseurs de l'actif dans leur ordre, chacun avec un lien vers sa page sur la
   source, pour vérifier une valeur à l'œil par rapport à la source. Cette section n'est pas affichée lorsque l'actif n'a aucun enrichisseur.

Bon à savoir :

- Les valeurs **suivent la période** choisie en haut de la page : l'onglet affiche la valeur que chaque élément avait à la
  fin de cette période, et les graphiques des cartes la couvrent. Un élément sans valeur sur la période indique *non
  disponible*.
- La taille du fonds, la capitalisation boursière, les rendements, la duration et les intérêts courus changent à chaque
  lecture. Lorsqu'une source n'a pas confirmé l'une de ces valeurs depuis plus de 30 jours, la mention *Confirmé le …, pas à
  jour* s'affiche sous la valeur.
- Un **point** sur l'onglet **Profil** signifie que l'actif n'a aucun enrichisseur : rien ne maintient son profil à jour.

## 🎟️ Les coupons d'une obligation {: #coupons }

Sur un actif de type **Obligation**, la carte **Coupons** indique quand l'obligation paie et combien pour 100 de nominal,
du début de la période de la page à l'échéance.

<div class="lf-screenshot-carousel" data-carousel="carousel-profile-coupons" data-carousel-interval="6000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="detail-profile-coupons" data-title="Coupon fixe" alt="La carte Coupons d'une obligation à taux fixe : le prochain coupon avec son jour et son montant pour 100, la jouissance, l'échéance, la fréquence, le type et le décompte des jours, le graphique avec les bandes Taux et Coupons, et le tableau des jours de paiement, chacun à 2,00 pour 100">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="detail-profile-coupons-floating" data-title="Coupon variable" alt="La carte Coupons d'une obligation à taux variable : le prochain coupon à 1,90 pour 100, les suivants à fixer, et la prime de fidélité de 0,80 au dernier jour de paiement">
</div>

Cliquez sur un coupon du graphique pour trouver sa ligne dans le tableau, ou sur une ligne pour trouver son coupon dans
le graphique.

!!! example "Ce que signifie 2,00 pour 100"

    Qui détient 1 000 de nominal reçoit 20,00 à chaque paiement, avant impôts.

Bon à savoir :

- Un coupon *payé* est un coupon dont le jour de paiement est passé. Si l'argent **vous** est parvenu, c'est le Tableau
  de bord qui le dit, dans le [Calendrier des coupons](../../../dashboard/coupon-calendar.md) des obligations que vous
  détenez.
- *À fixer* signifie que la date est connue et que le montant ne l'est pas encore, comme pour les coupons plus lointains
  d'une obligation à taux variable.
- La carte lit le profil **d'aujourd'hui**, quelle que soit la période. La période décide seulement à partir de quel jour
  commence le tableau, et à partir de quel jour *prochain* et les jours sont comptés.

### 🧩 Les données dont le calendrier a besoin {: #coupons-missing }

Quand il manque quelque chose, la carte le nomme, avec à côté un bouton **Modifier les données** pour [le saisir à la
main](changes.md#edit-data). Pour une obligation cotée, un [enrichisseur](enrichers.md) peut le renseigner pour vous.

| Donnée | Ce qu'elle apporte |
|--------|--------------------|
| **Échéance** et **Fréquence du coupon** | Les jours de paiement. Sans elles, pas de calendrier. À une obligation **Zéro coupon**, l'échéance suffit. |
| **Date de jouissance** | Les coupons déjà payés. Sans elle, ils sont listés à partir du premier prix enregistré ; sans prix plus ancien, à partir d'aujourd'hui, ou de la fin de la période si elle vient avant. Une ligne sous le calendrier le précise. |
| **Type de coupon** | La façon de lire les montants. Sans lui, les jours sont là, et un montant seulement pour une période qui a son propre **Coupon par période**. |
| **Coupon annuel** ou **Coupon par période** | Le montant d'un coupon **Fixe**. |
| **Calendrier des coupons** | Les montants d'un coupon **Progressif**, un taux par tranche de temps. |
| **Coupon par période**, mis à jour à chaque période | Le montant d'un coupon **Variable**, **Indexé sur l'inflation** ou **Structuré**. Une période sans valeur reste *à fixer*. |
| **Prime de fidélité** | Un second montant au dernier jour de paiement, réservé à ceux qui détiennent le titre de l'émission à l'échéance. |

Une obligation **Zéro coupon**, ou qui paie **À l'échéance**, n'a aucun coupon à lister : le graphique montre seulement
son échéance.

---

## 🔌 D'où viennent les données {: #where-from }

Chaque actif lit son profil auprès de ses propres **enrichisseurs**, des sources telles que justETF, Yahoo Finance ou
Borsa Italiana, dans un ordre que vous choisissez. Ils lisent une fois par semaine, et chaque fois que vous le demandez.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="enrichers-window" alt="La fenêtre « Enrichisseurs de l'actif » pour un actif sans enrichisseur : justETF et ESMA reconnus et choisis, Yahoo Finance trouvé uniquement par son ticker et laissé de côté, et Recherche en ligne ouverte avec trois résultats Yahoo Finance, chacun prêt à être ajouté avec +" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- 🔌 **[Enrichisseurs](enrichers.md){: #enrichers }** — quelles sources existent, comment les [choisir](enrichers.md#choose-enrichers){: #choose-enrichers } et
  [quand le profil est lu](enrichers.md#when-read){: #when-read }
- 🔄 **[Réaligner](realign.md){: #refresh }** — relire un actif, ou [tous les actifs](realign.md#refresh-all){: #refresh-all } ; que faire lorsqu'un
  actif n'a [aucun enrichisseur](realign.md#no-enricher){: #no-enricher }
- ✏️ **[Corriger les données et consulter l'historique](changes.md)** — [saisir une valeur à la main](changes.md#edit-data){: #edit-data }, les
  [dernières modifications](changes.md#latest-changes){: #latest-changes } et l'[historique](changes.md#data-history){: #data-history } de chaque élément

---

## 🔗 Voir aussi

- 🗂️ **[Classification](../classification.md)** — La distribution sectorielle et géographique en détail
- ➕ **[Créer et modifier](../../create-edit/index.md)** — Le formulaire de l'actif, où les enrichisseurs sont choisis
- 🔌 **[Fournisseurs](../../providers/index.md)** — justETF, Yahoo Finance, Borsa Italiana, CoinGecko et les autres sources
- 🕐 **[Planificateur de données de marché](../../../../admin/settings/scheduler.md#market-data-scheduler)** — Pour les administrateurs : le jour et l'heure de la lecture hebdomadaire
