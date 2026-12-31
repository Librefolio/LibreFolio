# 🗓️ Calendrier des coupons

Quand vos obligations paient-elles, combien, et l'argent est-il arrivé ? La carte **Calendrier des coupons**, en bas de
l'onglet **Vue d'ensemble** du Tableau de bord, réunit les coupons de toutes vos obligations.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="coupons-months" alt="La carte Calendrier des coupons dans la vue Par mois : en haut Encaissé sur la période, Attendus dans les 12 prochains mois et Prochain coupon, puis une barre par mois, pleine pour les coupons encaissés, teintée pour ceux attendus, et le tableau des jours de paiement" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

La carte apparaît lorsque vous avez détenu au moins un actif de type **Obligation** entre le début de la période et
aujourd'hui. La page d'un courtier affiche la même carte pour ce seul courtier, avec les
[montants entiers](../brokers/index.md#broker-page-is-dashboard) au lieu de votre part.

---

## ▶️ Lire vos coupons {: #read-your-coupons }

1. Dans l'onglet **Vue d'ensemble**, descendez jusqu'à **Calendrier des coupons**.
2. Choisissez **Par mois** ou **Par obligation**. La carte retient votre choix.
3. Cliquez sur un mois, ou sur un coupon de la ligne d'une obligation : ses lignes sont mises en évidence dans le
   tableau du dessous. Un second clic annule le choix.
4. Cliquez sur une ligne du tableau pour ouvrir le [profil](../assets/detail/profile/index.md#coupons) de l'obligation.

---

## 🔢 Les chiffres du haut {: #figures }

| Chiffre | Ce qu'il vous dit |
|---------|-------------------|
| **Encaissé sur la période** | Les coupons que vous avez encaissés, avant impôts, parmi ceux payables sur la période. En dessous, combien de coupons de la période sont *non enregistrés*. |
| **Attendus dans les 12 prochains mois, brut** | Ce que vos obligations devraient payer dans les 12 mois qui suivent la fin de la période, avant impôts. Les coupons encore à fixer sont comptés à côté, pas dans le montant. |
| **Prochain coupon** | Le premier jour de paiement à partir de la fin de la période, le nombre de jours qui en sépare, et son obligation. |

Un coupon appartient à son **jour de paiement**, pas au jour où le courtier le crédite : un coupon du 30 juin crédité le
2 juillet compte en juin.

??? info "Une période qui se termine dans le passé"

    Le prochain coupon, les jours et les 12 mois sont comptés à partir de la fin de la période, et une ligne de la carte
    l'indique. Les états sont toujours ceux d'aujourd'hui. Les 12 mois peuvent alors contenir des coupons que vous avez
    déjà reçus : ils restent dans le montant attendu, et *déjà encaissés* montre combien en est arrivé.

---

## 📊 Par mois {: #by-month }

Une barre par mois, jusqu'à la dernière échéance : combien rentre, et quand. Ses parties disent
où en est l'argent : pleine, il est encaissé ; teintée, attendu ; hachurée avec **?**, encore à fixer ; ambre avec **!**,
il devait arriver et n'a aucun encaissement enregistré.

## 📏 Par obligation {: #by-bond }

Une ligne par obligation, de son premier jour d'intérêts à son échéance : quelle obligation paie, et depuis quand elle
est à vous.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="coupons-bonds" alt="La carte Calendrier des coupons dans la vue Par obligation : une ligne par obligation avec une piste tant que vous la détenez, une capsule par coupon (encaissé ou attendu), un drapeau à l'échéance et la marque d'aujourd'hui, puis le tableau des jours de paiement" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Une piste marque le temps où vous détenez l'obligation. Un coupon payé en dehors n'était pas à vous : c'est un point
que vous pouvez lire, et il n'a pas de ligne dans le tableau.

Sur une ligne aux coupons trop proches, les capsules se resserrent et perdent leur signe. Zoomez pour le revoir.

---

## 📋 Les jours de paiement {: #payment-days }

Le tableau liste chaque coupon de vos obligations, du début de la période à l'échéance, et s'ouvre sur le prochain.
**Votre nominal** est ce que vous déteniez au début du jour de paiement ; pour un coupon futur, ce que vous détenez
aujourd'hui. Le montant attendu en découle.

Les lignes de la période ont un fond teinté, le même que la période dans le graphique **Par obligation**.

!!! example "De 100 à votre nominal"

    Vous détenez 5 000 de nominal d'une obligation qui paie 2,00 pour 100, deux fois par an. Chaque ligne indique
    **Attendu, brut 100,00 EUR**. Quand le coupon arrive avec 26,00 EUR d'impôt lié, **Encaissé** indique 100,00 EUR et,
    en dessous, *net 74,00 EUR*.

Un impôt dans une autre devise est converti dans celle du coupon au taux de change du jour où le coupon est arrivé :
100,00 USD avec 12,50 EUR d'impôt, à 1,10, donnent *net 86,25 USD*. Sans ce taux, la ligne indique le brut et pas de net.

Les montants d'une ligne sont dans la devise de l'obligation. Les chiffres du haut et les barres sont dans la devise du
Tableau de bord. Le remboursement du capital n'est pas un coupon : il n'est dans aucune ligne ni dans aucun total.

### 🎁 La prime de fidélité {: #loyalty-bonus }

La **prime de fidélité** d'une obligation, payée à l'échéance, est dans la ligne du dernier coupon. Elle est réservée à
ceux qui détiennent le titre de l'émission à l'échéance.

Votre montant attendu la compte sur le nominal détenu sans interruption depuis la date de jouissance : le plus bas que
vous ayez eu à la fin d'une journée. Quand il diffère de votre nominal du jour, la ligne l'indique.

!!! example "La prime sur ce que vous déteniez depuis le début"

    Vous achetez 10 000 de nominal à la date de jouissance du titre, puis 5 000 un an plus tard. Avec une prime de
    fidélité de 0,80 pour 100, le calendrier la compte sur 10 000 : 80,00 EUR.

    Les coupons payés après le second achat comptent sur 15 000.

??? info "Un titre hérité, ou déplacé entre courtiers"

    Le calendrier peut afficher une prime plus faible que celle qui vous est due, car il voit une interruption : un
    héritage, ou un déplacement entre courtiers dont les deux mouvements sont à des jours différents.

    Sur la page du courtier d'arrivée, et quand vous filtrez le Tableau de bord sur lui, même un déplacement fait en un
    seul jour est une interruption.

### 🚦 Quand un coupon est encaissé ou attendu {: #states }

| État | Quand vous le voyez |
|------|---------------------|
| **encaissé** | Une transaction **Intérêts** de cette obligation correspond au jour de paiement. |
| **attendu** | Le jour de paiement est aujourd'hui ou plus tard, vous détenez l'obligation et le montant est connu. |
| **date seule** | Comme ci-dessus, mais le montant est encore à fixer, comme pour les prochains coupons d'une obligation à taux variable. |
| **non enregistré** | Le jour de paiement est passé, l'obligation était à vous et aucun intérêt ne lui correspond. |

Un intérêt correspond au jour de paiement le plus proche, de 3 jours avant à 15 jours après. S'il a un **Événement Lié**,
il correspond au jour de paiement le plus proche de l'événement, même si l'argent est arrivé tard.

**Un coupon reste *non enregistré* ?** Ajoutez la transaction **Intérêts** avec l'obligation comme actif, ou importez le
rapport du courtier qui la contient. Si l'intérêt est déjà là mais loin du jour de paiement, ouvrez-le et renseignez son
[**Événement Lié**](../transactions/form.md).

---

## 🧩 Quand il manque quelque chose {: #missing }

Les lignes sous le tableau nomment chaque obligation que le calendrier ne peut pas compter entièrement :

| La carte indique | Que faire |
|------------------|-----------|
| *sans calendrier ; manquent : …* | Il manque au profil de l'obligation son **Échéance** ou sa **Fréquence du coupon**. Cliquez sur **Ouvrir le profil** et [ajoutez-les](../assets/detail/profile/index.md#coupons-missing). |
| *vos montants ne peuvent pas être calculés ; manquent : …* | Les dates sont là, pas les montants. Cliquez sur **Ouvrir le profil** et [ajoutez les données indiquées](../assets/detail/profile/index.md#coupons-missing). |
| *prime de fidélité non comptée dans les montants attendus : la date de jouissance manque* | Les coupons sont comptés, pas la prime. Cliquez sur **Ouvrir le profil** et ajoutez la [**Date de jouissance**](../assets/detail/profile/index.md#coupons-missing). |
| *manquent : la quantité en nominal* | Le prix de l'obligation n'est pas pour 100 (**Unités par prix unitaire** dans le [formulaire de l'actif](../assets/create-edit/index.md)), sa quantité ne peut donc pas se lire comme un nominal. Si son prix est pour 100, corrigez ce champ. |
| *… n'a trouvé aucun coupon* | Un intérêt de la période est trop loin de tout jour de paiement. Renseignez son **Événement Lié**, comme ci-dessus. |
| *Taux de change manquants pour …* | Les coupons qui ont besoin de ces taux sont exclus des totaux. S'il ne manque que le taux d'un impôt, c'est le net qui manque. [Synchronisez la paire](../fx/sync.md). |

---

## 🔗 Voir aussi

- 👤 **[Les coupons dans le profil d'une obligation](../assets/detail/profile/index.md#coupons)** : le calendrier pour 100 de nominal, et les données dont il a besoin
- 📊 **[Tableau de bord](index.md)** : la période, la devise et le filtre des courtiers que la carte suit
- 💸 **[Dividendes et intérêts](../../financial-theory/instruments/transaction-types/dividend-interest.md)** : la transaction qui enregistre un coupon
