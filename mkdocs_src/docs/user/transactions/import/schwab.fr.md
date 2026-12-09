# <img src="https://www.schwab.com/favicon.ico" alt=""> Charles Schwab

!!! info "Beta"

    Ce plugin est en **Bêta** — testé avec des fichiers d'exemple, mais des cas particuliers peuvent exister.

## 📥 Comment exporter

Pour exporter l'historique de vos transactions depuis Charles Schwab :

1. Connectez-vous à votre [Charles Schwab Client Portal](https://www.schwab.com).
2. Allez dans l'onglet **Accounts** et sélectionnez **History**.
3. Sélectionnez le compte que vous souhaitez exporter (si vous possédez plusieurs comptes).
4. Sélectionnez la plage de dates souhaitée.
5. Cliquez sur le lien **Export** (généralement situé dans le coin supérieur droit du tableau des transactions) et sélectionnez **CSV**.
6. Enregistrez le fichier sur votre ordinateur.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
 <!-- [Screenshot Placeholder: Charles Schwab Portal - History tab and Export link] -->
</div>

## ⚠️ Pièges courants

!!! warning "Ne modifiez pas la structure du fichier"

    Le parseur BRIM ignore sans message une ligne dont l'**Action** est vide, et ignore avec un avertissement une ligne dont l'**Action** est inconnue ou dont la date est invalide. Ne modifiez pas manuellement l'export.

## 📝 Notes

- Prise en charge des paramètres CSV au format US (structures de date MM/DD/YYYY et devises en USD).
- Analyse les transactions d'achat/vente, les paiements de dividendes, les réinvestissements (les lignes de liquidités et d'actions d'un dividende réinvesti) et les intérêts créditeurs.
- **Wire Funds**, **MoneyLink Transfer** et **Internal Transfer** deviennent un dépôt ou un retrait selon le signe de **Amount** ; **Wire Sent** est un retrait.
- **Advisor Fee** et **ADR Mgmt Fee** deviennent des frais ; **Foreign Tax Paid** devient un impôt.
- Une ligne de dividende sans ticker (par exemple d'un fonds monétaire) est importée comme un intérêt, avec un avertissement.
- Les opérations sur titres (Stock Split, Reverse Split, Stock Merger, Name Change, Spin-Off, Journaled Shares, Conversion, Stock Div Dist) sont importées comme des ajustements portant le tag `corporate-action` ; une ligne de quantité 0 est ignorée avec un avertissement.
- Une valeur **Fees & Comm** non nulle est importée comme une ligne de frais distincte.

## ⚠️ Limites {: #limits }

- **La commission compte deux fois.** L'**Amount** d'un achat ou d'une vente inclut déjà la valeur **Fees & Comm**, et cette valeur est aussi importée comme une ligne **Frais** distincte. Tant que LibreFolio ne relie pas les deux, votre trésorerie est inférieure à celle de Schwab de la somme de ces commissions. Après l'import, supprimez les lignes **Frais**, ou retirez la commission du montant de chaque transaction et conservez les frais, [liés à la transaction](../form.md).

## 🔗 Référence pour les Développeurs

→ [Charles Schwab Provider — Détails d'Implémentation](../../../developer/backend/brim/providers_list.md)
