# 📝 Formulaire de transaction

Le formulaire de transaction ajoute ou modifie une transaction — ou une paire liée — dans l'[espace de travail groupé](index.md#bulk-workspace). Il affiche aussi une transaction en lecture seule lorsque vous double-cliquez dessus dans une liste. Seuls les champs dont le type choisi a besoin apparaissent.

<div class="lf-screenshot-carousel" data-carousel="transactions" data-carousel-interval="3000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="transactions" data-name="form-modal" data-title='<img src="/LibreFolio/static/icons/transactions/buy.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> ACHAT' alt="Achat">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-sell" data-title='<img src="/LibreFolio/static/icons/transactions/sell.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> VENTE' alt="Vente">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-dividend" data-title='<img src="/LibreFolio/static/icons/transactions/dividend.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> DIVIDENDE' alt="Dividende">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-interest" data-title='<img src="/LibreFolio/static/icons/transactions/interest.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> INTÉRÊT' alt="Intérêt">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-deposit" data-title='<img src="/LibreFolio/static/icons/transactions/deposit.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> DÉPÔT' alt="Dépôt">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-withdrawal" data-title='<img src="/LibreFolio/static/icons/transactions/withdrawal.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> RETRAIT' alt="Retrait">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-fee" data-title='<img src="/LibreFolio/static/icons/transactions/fee.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> FRAIS' alt="Frais">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-tax" data-title='<img src="/LibreFolio/static/icons/transactions/tax.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> IMPÔT' alt="Impôt">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-adjustment" data-title='<img src="/LibreFolio/static/icons/transactions/adjustment.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> AJUSTEMENT' alt="Ajustement">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-transfer" data-title='<img src="/LibreFolio/static/icons/transactions/transfer.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> TRANSFERT' alt="Transfert d'actif">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-fxconversion" data-title='<img src="/LibreFolio/static/icons/transactions/fx-conversion.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> CONVERSION FX' alt="Conversion FX">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-cash-transfer" data-title='<img src="/LibreFolio/static/icons/transactions/cash-transfer.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> VIREMENT' alt="Virement">
</div>

---

## ✍️ Remplir le formulaire

1. Choisissez le **Type**, puis le **Courtier** s'il n'est pas déjà défini.
2. Remplissez la section **Obligatoire** : la **Date**, l'**Actif** et sa quantité lorsque le type en a une, et le montant en espèces.
3. Ouvrez **Optionnel** pour les **Étiquettes**, une **Description** ou, sur les dividendes, les intérêts et les ajustements, un **Événement lié**.
4. Cliquez sur **Appliquer** pour placer la ligne dans l'espace de travail ; **Tout enregistrer** dans l'espace de travail l'écrit.

Quelques règles permettent de saisir rapidement :

- **Les montants sont des totaux** — le montant que vous enregistrez est le total payé ou reçu, jamais le prix par part (*Montant total (et non par part)*). Sur un achat ou une vente, vous pouvez saisir à la place le prix unitaire : voir [Total ou prix unitaire](#unit-price).
- **Saisissez des nombres positifs** — le formulaire ajoute le signe moins là où l'argent ou les unités sortent : le paiement d'un achat, les unités d'une vente, un retrait, des frais, un impôt. Seule la quantité d'un **Ajustement** prend un signe : positive, elle ajoute des unités ; négative, elle en retire.
- **Des vérifications au fil de la saisie** — une fois les champs obligatoires remplis, le formulaire vérifie la saisie par rapport à votre registre et aux autres lignes de l'espace de travail, et liste tout problème en haut. Une valeur qu'il ne peut pas lire, ou dont le signe est incorrect, passe en rouge et **Appliquer** attend : voir [Valider maintenant](#validate-now).
- **Courtier ou actif manquant ?** — **Créer nouveau** dans la liste des courtiers, ou **Nouvel actif** dans la liste des actifs, le crée sans quitter le formulaire.
- **Événement manquant ?** — **+ Nouvel événement** dans le champ **Événement lié** crée l'événement de l'actif et le lie. Si l'actif possède déjà un événement de ce type à cette date, la fenêtre affiche celui-ci à la place, sans jamais l'écraser : utilisez-le, ou modifiez-le si vous l'avez saisi à la main ([Nouvel événement depuis une transaction](../assets/detail/events.md#new-event)).

??? info "📅 Dates que le formulaire refuse ou met en doute"

    - Une date qu'il ne peut pas lire, ou une date dans le futur, reste affichée en rouge ; la date précédente n'est pas utilisée à sa place.
    - Les dates de transaction peuvent remonter jusqu'à l'an 1 et aller jusqu'à demain, mais le formulaire lui-même s'arrête à aujourd'hui. Une date postérieure à demain est refusée avec un message du type *Date : ne doit pas être postérieure au 2026-10-18*, lorsque nous sommes le 17 octobre 2026.
    - Une date antérieure à 1900 est presque toujours une faute de frappe : une bannière ambre pose la question et **Appliquer** attend que vous cliquiez sur **Oui, la date est correcte**. Changez la date et il redemande ; une fois confirmée, la date est enregistrée comme n'importe quelle autre.

<div id="cost-basis"></div>

??? info "💰 Coût de base des unités entrantes — pour les Ajustements et les Transferts d'actifs"

    Lorsqu'un **Ajustement** ajoute des unités, ou du côté récepteur d'un **Transfert d'actif**, le formulaire demande combien ces unités ont coûté :

    - **Auto** — LibreFolio le calcule selon le [prix de revient unitaire (PRU)](../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md) ; appuyez sur **⚡ Valider maintenant** pour le voir.
    - **Manuel** — vous le saisissez.

    Un **Ajustement** qui retire des unités ne demande aucun coût : il n'a pas de valeur. Les unités quittent seulement la quantité, et leur coût est comptabilisé comme une moins-value réalisée. Pour enregistrer une vente, utilisez une **Vente**.

    - **Auto** calcule la moyenne chez le courtier d'envoi d'un transfert, ou chez le courtier de l'ajustement lui-même. Si ce courtier ne détient aucune unité de l'actif ce jour-là, ou seulement des unités dont le coût est inconnu, il n'y a rien à moyenner : **Auto** est refusé et rien n'est enregistré. Choisissez plutôt **Manuel**.
    - **Manuel** ne peut pas rester vide ni être négatif : la ligne est signalée et rien n'est enregistré tant que vous n'avez pas saisi 0 ou plus, ou choisi **Auto**. Cela vaut aussi lorsque vous modifiez une transaction enregistrée : elle a besoin d'un coût de base.
    - **0** est le coût des nouvelles actions d'une division d'actions. Les unités à 0 comptent comme gratuites, et non comme inconnues : une moyenne **Auto** ultérieure chez leur courtier les compte à 0.
    - **Un don** : saisissez 0, ou ce que le donateur a payé pour ces unités. Le coût du donateur maintient le prix de revient unitaire, et la plus-value sur laquelle vous pourriez être imposé, plus proches des valeurs réelles.
    - Si un taux de change manque, le lien **Synchroniser les taux de change** le récupère.

---

## 🧮 Total ou prix unitaire {: #unit-price }

Sur un **Achat** ou une **Vente**, et sur tout autre type simple comportant à la fois une quantité et un montant en espèces, **Total** et **Prix unitaire** près du champ de montant indiquent comment lire le nombre que vous avez saisi. Le formulaire calcule l'autre sous le champ ; ce qui est enregistré est toujours le **total**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="form-unit-price" alt="Le formulaire d'un Achat avec une quantité de 12 et Prix unitaire activé : le champ de montant contient 83,4 et la ligne dessous indique = 1 000,80 au total" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! example "Quand le total du courtier diffère"

    Vous avez acheté 12 actions à 83,40 : **Prix unitaire** indique *= 1 000,80 au total*. Votre courtier vous a en fait facturé 1 000,90 : appuyez sur **Total** et saisissez *1 000,90* ; dessous vous lisez *= 83,408333333333 par unité*. Le montant enregistré est *1 000,90*.

- Changer de bouton conserve le nombre que vous avez écrit et le lit dans l'autre sens.
- L'actif et la quantité doivent être renseignés ; sans eux, rien n'est calculé.
- Une obligation cotée pour 100 fonctionne comme se lit sa cotation (*= 98,55 pour 100 unités*) : la quantité est divisée par le *prix pour N unités* de l'actif.
- Une transaction enregistrée s'ouvre sur **Total**, avec le prix unitaire calculé dessous ; les boutons n'apparaissent que lorsque vous pouvez modifier.
- Les types sans quantité ou sans montant, les transferts et les changes n'ont pas de boutons, et la grille de l'[espace de travail groupé](bulk-workspace.md) non plus.

??? info "🔢 Comment le formulaire calcule et arrondit"

    Le formulaire calcule immédiatement, sur les chiffres exacts que vous avez saisis, sans erreur d'arrondi due aux nombres à virgule flottante. Les montants gardent 6 décimales et les prix unitaires 12 ; les égalités sont arrondies au chiffre pair (*half-even*). Une valeur trop longue est signalée en rouge. Le prix unitaire est dans la devise du montant.

---

## ⚡ Valider maintenant {: #validate-now }

**⚡ Valider maintenant** est toujours cliquable, même sur un formulaire que vous venez d'ouvrir, et fonctionne de la même manière pour une transaction simple, une paire de transfert et un change de devises. Il examine le formulaire en deux étapes, avant que quoi que ce soit ne quitte votre ordinateur :

1. **Champs obligatoires** — la date, le courtier, l'actif et sa quantité lorsque le type en a une, et le montant en espèces. Pour une paire, il vérifie aussi l'autre côté : le courtier récepteur et la seconde date, et, pour un change de devises, les deux montants et les deux devises.
2. **Ce que vous avez saisi** — une date illisible, une quantité ou un montant qui n'est pas un nombre valide ou qui comporte trop de chiffres, un signe incorrect (comme une quantité négative sur un achat), ou la même devise ou le même courtier des deux côtés.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="form-validate-now" alt="Un nouveau formulaire de transaction après Valider maintenant : la date illisible abc et la quantité 0 en rouge, et le compteur 2 champs à corriger à côté du bouton" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Une valeur **manquante** reçoit un contour rouge, une valeur **mal écrite** est en rouge sur le champ, et le focus se place sur la première, en partant du haut. Chaque marque disparaît dès que vous corrigez son champ.

Tant que le compteur n'est pas à zéro, rien n'est envoyé au serveur, *valide* n'apparaît pas et **Appliquer** reste désactivé. Ensuite, l'appui suivant interroge le serveur, qui affiche *valide* ou les problèmes qu'il trouve dans votre registre et dans les autres lignes de l'espace de travail.

---

## 📎 Frais liés {: #linked-charges }

Des **Frais** ou un **Impôt** peuvent être liés à la transaction pour laquelle ils ont été payés. Le formulaire d'un Achat, d'une Vente, d'un Dividende, d'un Intérêt, d'un Dépôt, d'un Retrait ou d'une Récompense liste ses frais dans **Frais liés**, avec **+ Frais** et **+ Impôt** ; le formulaire de Frais ou d'un Impôt affiche **Liée à**.

Comment utiliser les deux : [Frais liés dans le formulaire](linked-charges/form.md).

---

## 🏷️ Types de transactions

Le [guide de théorie financière](../../financial-theory/instruments/transaction-types/index.md) explique chaque type en détail.

### 🧾 Transactions simples

| Type | Ce qu'il enregistre | Théorie |
|------|-----------------|--------|
| ![](../../static/icons/transactions/buy.png){: width="24" style="vertical-align: middle;" } **Achat** | Unités d'un actif achetées, et le total payé | [📖 Lire](../../financial-theory/instruments/transaction-types/buy-sell.md) |
| ![](../../static/icons/transactions/sell.png){: width="24" style="vertical-align: middle;" } **Vente** | Unités d'un actif vendues, et le total reçu | [📖 Lire](../../financial-theory/instruments/transaction-types/buy-sell.md) |
| ![](../../static/icons/transactions/dividend.png){: width="24" style="vertical-align: middle;" } **Dividende** | Espèces versées par un actif que vous détenez | [📖 Lire](../../financial-theory/instruments/transaction-types/dividend-interest.md) |
| ![](../../static/icons/transactions/interest.png){: width="24" style="vertical-align: middle;" } **Intérêt** | Intérêts reçus, avec ou sans actif | [📖 Lire](../../financial-theory/instruments/transaction-types/dividend-interest.md) |
| ![](../../static/icons/transactions/deposit.png){: width="24" style="vertical-align: middle;" } **Dépôt** | Espèces que vous versez chez le courtier | [📖 Lire](../../financial-theory/instruments/transaction-types/deposit-withdrawal.md) |
| ![](../../static/icons/transactions/withdrawal.png){: width="24" style="vertical-align: middle;" } **Retrait** | Espèces que vous retirez du courtier | [📖 Lire](../../financial-theory/instruments/transaction-types/deposit-withdrawal.md) |
| ![](../../static/icons/transactions/fee.png){: width="24" style="vertical-align: middle;" } **Frais** | Des frais ou un autre coût, éventuellement liés à un actif | [📖 Lire](../../financial-theory/instruments/transaction-types/fee.md) |
| ![](../../static/icons/transactions/tax.png){: width="24" style="vertical-align: middle;" } **Impôt** | Un impôt payé, éventuellement lié à un actif | [📖 Lire](../../financial-theory/instruments/transaction-types/fee.md) |
| ![](../../static/icons/transactions/adjustment.png){: width="24" style="vertical-align: middle;" } **Ajustement** | Unités ajoutées ou retirées sans espèces : une division, un don, une position ouverte ailleurs | [📖 Lire](../../financial-theory/instruments/transaction-types/adjustment.md) |
| ![](../../static/icons/transactions/reward.png){: width="24" style="vertical-align: middle;" } **Récompense** | Unités reçues en nature — staking, airdrop, action gratuite — avec leur valeur le jour de leur arrivée, qui compte comme un revenu. Le formulaire suggère cette valeur à partir de l'historique de prix de l'actif (la clôture de ce jour, par unité) ; modifiez-la si la plateforme en indique une autre | [📖 Lire](../../financial-theory/instruments/transaction-types/reward.md) |

### 🔗 Transactions liées {: #composite-transactions }

Une opération liée est enregistrée sous la forme de deux transactions liées, que le formulaire affiche comme une seule, avec un côté **De** et un côté **Vers**. Chaque côté a sa propre date, et la flèche **Inverser les côtés** inverse le sens. Dans un change de devises, les deux dates coïncident généralement : elles diffèrent lorsque le courtier crédite la nouvelle devise un autre jour.

| Type | Ce qu'il enregistre | Théorie |
|------|-----------------|--------|
| ![](../../static/icons/transactions/transfer.png){: width="24" style="vertical-align: middle;" } **Transfert d'actif** | Unités d'un actif déplacées entre deux de vos courtiers | [📖 Lire](../../financial-theory/instruments/transaction-types/transfer.md) |
| ![](../../static/icons/transactions/cash-transfer.png){: width="24" style="vertical-align: middle;" } **Virement** | Espèces déplacées entre deux de vos courtiers, dans une seule devise | [📖 Lire](../../financial-theory/instruments/transaction-types/cash-transfer.md) |
| ![](../../static/icons/transactions/fx-conversion.png){: width="24" style="vertical-align: middle;" } **Change de devises** | Une devise convertie en une autre, au sein d'un même courtier | [📖 Lire](../../financial-theory/instruments/transaction-types/fx-conversion.md) |

Un transfert exige deux courtiers différents ; un change de devises exige deux devises différentes. Deux lignes simples peuvent aussi être liées en une paire plus tard, et une paire peut être dissociée — voir [Lier ou dissocier une paire](index.md#link-pairs).

---

## 🔗 Voir aussi

- 📋 **[Transactions](index.md)** — la liste, les filtres et l'espace de travail groupé
- 📎 **[Frais liés](linked-charges/index.md)** — ce qu'ils sont, dans le formulaire, dans la liste et l'espace de travail
- 📥 **[Importer depuis le courtier](import/index.md)** — évitez la saisie manuelle grâce à un import BRIM
