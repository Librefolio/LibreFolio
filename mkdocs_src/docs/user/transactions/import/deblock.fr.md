# <img src="https://www.deblock.com/favicon.ico" alt=""> Deblock

!!! warning "Alpha — construite avec un utilisateur, en cours d'amélioration"

    Ce plugin est une **première version**, construite avec un utilisateur qui a partagé la structure de l'export réel et nous aide à l'affiner. Vérifiez chaque ligne importée ; tout signalement nous aide à l'améliorer, ou à améliorer le guide sur la façon d'obtenir l'export.

Deblock vous fournit un compte avec un IBAN et, à côté, un portefeuille crypto en auto-conservation. Dans LibreFolio, les deux forment **un seul courtier** : créez un unique courtier Deblock et importez-y ses fichiers.

## 📥 Comment exporter {: #export }

LibreFolio lit l'export des **transactions crypto** de Deblock : un fichier **CSV** couvrant un mois, disponible une fois ce mois clôturé. Téléchargez le fichier de chaque mois souhaité et importez-le dans LibreFolio. Pour la procédure d'importation pas à pas, consultez le **[Guide d'importation](how-to/index.md)**.

LibreFolio reconnaît le fichier d'après ses colonnes (`External ID`, `Transaction Timestamp`, `Timezone`, `Transaction Type`, `Transaction Description`, `Amount Sent`, `Currency Sent`, `Amount Received`, `Currency Received`, `Processing Fee Amount`…), et non d'après son nom.

## 📝 Ce qui est importé {: #imported }

| Ligne du fichier (`Transaction Type` / `Transaction Description`) | Dans LibreFolio |
|---|---|
| `Deposit` / `crypto transfer in` — cryptomonnaies reçues d'un autre portefeuille | Un **Ajustement** entrant de la cryptomonnaie : la quantité reçue, sans liquidités. |
| `Trade` / `onramp` — euros (ou une autre devise) envoyés, une cryptomonnaie reçue | Un **Achat** de la cryptomonnaie : la quantité est `Amount Received`, les liquidités sont `Amount Sent`, l'un et l'autre tels qu'écrits dans le fichier. |
| Les `Processing Fee` et les `Gas Fee` d'un `onramp`, dans la devise payée | Des **Frais** pour chacun, liés à l'achat de la même ligne. |

La description de chaque transaction se termine par l'`External ID` de la ligne, ce qui vous permet de la retrouver dans le fichier.

Les lignes n'indiquent la cryptomonnaie que par son ticker (`BTC`, `ETH`, `SOL`…) : LibreFolio la fait correspondre à un actif de votre bibliothèque lorsqu'un seul actif correspond exactement ; sinon, vous le sélectionnez dans le panneau **Résoudre les actifs** (voir [Correspondance des actifs](index.md#asset-mapping)).

## 🚧 Pas encore importé {: #not-yet }

Le plugin ne lit que ce qui a été observé jusqu'à présent dans un export Deblock réel. Ces lignes sont **exclues** :

- les retraits (par exemple `Withdrawal` / `crypto transfer out` : cryptomonnaies envoyées vers un autre portefeuille) ;
- les ventes d'une cryptomonnaie contre des euros ;
- le staking via Kamino ;
- les métaux précieux, ou une devise reçue à la place d'une cryptomonnaie ;
- des frais payés dans une autre devise que celle de l'achat (dans une cryptomonnaie, par exemple), ou des frais sur un dépôt : ici, la **ligne entière** est exclue, achat compris ;
- tout autre type de ligne.

Elles sont listées dans les avertissements d'importation, dans un avertissement ambre avec les lignes du fichier et un lien pour ouvrir une issue sur GitHub. Merci de le faire : avec un fichier réel (anonymisé), nous pourrons les ajouter. En attendant, ajoutez-les à la main.

## 🕛 Dates {: #dates }

Le fichier inscrit chaque instant en UTC (par exemple `2026-10-01T22:05:00Z`), et sa colonne `Timezone` indique le fuseau horaire de l'export. LibreFolio comptabilise la ligne au **jour de cet instant dans ce fuseau horaire** : avec `Europe/Paris`, l'exemple ci-dessus correspond au 2 octobre ; avec `UTC`, au 1er octobre.

Une ligne dont la `Timezone` est vide ou inconnue de LibreFolio (LibreFolio ne devine jamais de fuseau horaire), ou dont le jour est postérieur à aujourd'hui, n'est pas importée : elle est listée dans le second avertissement ambre, celui réservé aux lignes qui ne peuvent pas être lues.

## 🔢 Nombres {: #numbers }

Le séparateur décimal du fichier n'a pas encore été confirmé : LibreFolio suppose un **point** (`100.00`). LibreFolio ne devine pas un montant contenant une virgule, un espace ou un symbole monétaire : la ligne est listée parmi les lignes qui ne peuvent pas être lues, avec le même lien pour ouvrir une issue. Si votre fichier écrit `100,00`, veuillez le signaler.

## 📝 Notes {: #notes }

- Le plugin a été construit à partir des colonnes et des types de lignes d'un export mensuel réel, sans ses chiffres : le premier fichier réel peut révéler du nouveau, et les lignes inhabituelles peuvent ne pas encore être couvertes.
- Quelque chose ne va pas ? Veuillez [ouvrir une issue](https://github.com/Librefolio/LibreFolio/issues) avec un fichier d'exemple anonymisé.

## 🔗 Référence développeur {: #developer-reference }

→ [Fournisseur Deblock — Détails d'implémentation](../../../developer/backend/brim/providers_list.md)
