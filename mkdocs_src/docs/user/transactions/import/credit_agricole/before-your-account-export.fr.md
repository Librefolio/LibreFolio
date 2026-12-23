# 🕰️ Avant l'export du compte {: #before-your-account-export }

Votre liste de titres peut remonter plus loin que votre liste de compte : la banque fournit environ deux ans de mouvements de compte, mais la liste des titres remonte au jour de l'ouverture de votre dossier. LibreFolio importe aussi ces lignes de titres plus anciennes, de sorte que vos positions et vos coupons sont complets.

## 📥 Ce que vous obtenez

Une ligne de titres comportant de l'argent sur une période qu'aucun fichier de compte ne couvre (un achat, un coupon, un remboursement, une obligation arrivée à échéance) est importée **avec ses propres liquidités**, et sa description se termine par **[senza estratto conto]**.

- Un **achat** reçoit un **Dépôt** du même montant, le même jour, placé avant l'**Achat**.
- Un **remboursement** ou une **obligation arrivée à échéance** reçoit un **Retrait** du même montant, après la **Vente**.
- Un **coupon** est importé net, tel que le fichier l'indique, sans ligne supplémentaire.

Une notification d'information vous indique combien de lignes ont été importées de cette façon. Le solde initial de votre export de compte corrige ensuite le reste.

!!! example "Un achat avant l'export du compte"

    Votre liste de titres commence le 10/03/2023 par l'achat de BTP Demo 2030 pour 5 000,00 EUR. Votre liste de compte commence le 01/01/2025. LibreFolio importe un **Dépôt** de 5 000,00 EUR et un **Achat** de 5 000,00 EUR au 10/03/2023 : les liquidités ne passent jamais sous zéro et votre position existe à partir de ce jour.

!!! warning "Ces Dépôts et Retraits ne sont pas vos liquidités réelles"

    Ils servent seulement à équilibrer chaque opération. Votre salaire, vos factures et vos virements de ces années-là ne figurent pas dans la liste : les liquidités de cette période ne sont donc pas celles de votre banque.

## 📂 Uniquement le fichier des titres

Le fichier de compte est facultatif. Avec le seul fichier des titres, chaque ligne comportant de l'argent est importée de cette façon, et une notification indique qu'aucun export de compte n'a été téléversé. Vous pouvez ajouter le fichier de compte plus tard : voyez [Un second import](#second-import).

## 🧮 Un solde initial calculé par LibreFolio {: #a-starting-balance-worked-out-for-you }

L'export Excel indique votre **Saldo Iniziale** ; le CSV, non. Quand un CSV commence **avant** le premier solde de votre fichier Excel, LibreFolio calcule le solde de la veille du début du CSV : le solde Excel, moins ce que les lignes de compte intermédiaires ont fait bouger. Un avertissement affiche le montant et les deux dates, afin que vous puissiez le comparer avec votre relevé bancaire.

Les jours qu'aucun fichier de compte ne couvre entre les deux (un week-end, un mois que vous n'avez pas téléchargé) comptent comme des jours sans mouvement. L'avertissement les nomme. Si la banque a fait bouger de l'argent ces jours-là, le montant est faux : téléchargez la période manquante.

## 🔁 Un second import {: #second-import }

- **Les lignes déjà importées avec le compte** apparaissent dans le tableau de vérification mais ne sont jamais sélectionnées : elles tombent sur des jours qu'un import précédent contient déjà. Une notification les compte.
- **Un fichier de compte plus ancien ajouté plus tard** peut couvrir des jours dont les lignes ont été importées sans compte. Un avertissement indique combien et pour quelle période : supprimez les transactions de ce courtier et importez de nouveau tous ses fichiers ensemble.

??? info "Données d'une version précédente"

    Si vous avez importé Crédit Agricole avec une version précédente et que vous voulez l'historique antérieur à votre export de compte, supprimez les transactions Crédit Agricole de ce courtier et importez de nouveau.

<nav class="lf-step-nav" markdown>
[← Exporter depuis la banque](export-from-the-bank.md){ .lf-step-nav__prev }
[Téléverser le jeu →](index.md#upload-the-set){ .lf-step-nav__next }
</nav>
