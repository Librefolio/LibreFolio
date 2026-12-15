# <img src="https://www.coinbase.com/favicon.ico" alt=""> Coinbase

!!! info "Beta"

    Ce plugin est en **Beta** — testé avec des fichiers d'échantillon, mais des cas particuliers peuvent exister.

## 📥 Comment Exporter

Pour exporter votre relevé de transactions depuis Coinbase :

1. Connectez-vous à votre [compte Coinbase](https://www.coinbase.com).
2. Cliquez sur votre photo de profil dans le coin supérieur droit, puis sélectionnez **Taxes** ou **Statements**.
3. Sous la section **Reports**, localisez **Transaction History**.
4. Cliquez sur **Generate Report**, sélectionnez **CSV** comme type de fichier et choisissez la plage de dates souhaitée.
5. Une fois le rapport prêt, téléchargez le fichier CSV sur votre ordinateur.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
 <!-- [Screenshot Placeholder: Coinbase Taxes/Reports - Generate Transaction History CSV report] -->
</div>

## ⚠️ Pièges Courants

!!! warning "Type de Rapport Incorrect"

    Assurez-vous de télécharger le rapport **Transaction History**. Les autres rapports (comme les déclarations fiscales, les résumés de solde ou les rapports de registre d'actifs spécifiques) sont structurés différemment et ne seront pas analysés correctement.

!!! warning "Conversions USD/EUR"

    L'analyseur Coinbase traite les échanges de cryptos, les achats, les ventes et les frais. Assurez-vous que la devise d'affichage de votre compte correspond à la devise principale de votre portefeuille LibreFolio pour éviter les écarts de taux de change.

## 📝 Notes

- Importe les achats, les ventes et les récompenses. Les lignes **Send** et **Receive** sont ignorées : ce sont des transferts entre portefeuilles, pas des transactions.
  Les lignes **Convert** (une crypto échangée contre une autre) sont exclues, avec un avertissement : saisissez-les à la main.
- Des frais dans la colonne `Fees and/or Spread` sont une ligne **Frais** [liée à l'achat, à la vente ou à la récompense de leur ligne](../form.md#linked-charges).
  Le montant d'une opération est sans les frais : avec les frais, il donne le `Total (inclusive of fees and/or spread)` du fichier.
- Les **revenus de staking, revenus de récompenses et récompenses d'apprentissage** sont importés comme des transactions **Récompense** : les unités que vous avez reçues,
  sans liquidités, à la valeur que Coinbase donne dans la colonne `Subtotal` (la valeur d'une unité est `Subtotal` ÷ quantité).
  Cette valeur est à la fois leur coût d'achat et votre revenu.
- La devise de chaque ligne est celle de la colonne `Price Currency` ; une ligne avec un montant et sans devise est laissée de côté, avec un avertissement. Les symboles €, $ et £ sont
  retirés des montants.

??? info "Données d'une version précédente"

    Les récompenses importées par une version précédente sont des transactions **Ajustement**. Réimporter leur fichier marque chaque
    récompense comme doublon probable de cette ligne et la laisse non sélectionnée : rien n'est compté deux fois.

    Un achat ou une vente peut inclure ses frais dans le montant et avoir aussi une ligne **Frais** pour ces mêmes
    frais, qui sont alors comptés deux fois. Supprimez ces transactions et importez de nouveau le fichier.

## 🔗 Référence pour les Développeurs

→ [Coinbase Provider — Détails d'Implémentation](../../../developer/backend/brim/providers_list.md)
