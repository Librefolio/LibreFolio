# <img src="https://www.schwab.com/favicon.ico" alt=""> Charles Schwab

!!! info "Bêta"

    Ce plugin est en **Bêta** — testé avec des fichiers d'exemple, mais des cas limites peuvent subsister.

## 📥 Comment exporter

Pour exporter votre historique de transactions depuis Charles Schwab :

1. Connectez-vous à votre [portail client Charles Schwab](https://www.schwab.com).
2. Accédez à l'onglet **Accounts** et sélectionnez **History**.
3. Sélectionnez le compte que vous souhaitez exporter (si vous en avez plusieurs).
4. Sélectionnez la plage de dates souhaitée.
5. Cliquez sur le lien **Export** (généralement situé dans le coin supérieur droit du tableau des transactions) et sélectionnez **CSV**.
6. Enregistrez le fichier sur votre ordinateur.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <!-- [Emplacement de capture d'écran : portail Charles Schwab - onglet History et lien Export] -->
</div>

## ⚠️ Pièges courants

!!! warning "Ne pas modifier les en-têtes"

    Le parseur BRIM ignore sans message une ligne dont le champ **Action** est vide, et laisse de côté une ligne dont le champ **Action** est inconnu ou dont la date est invalide, en la listant dans un avertissement avec un lien pour ouvrir une issue sur GitHub. Ne modifiez pas manuellement l'export.

## 📝 Notes

- Prend en charge les paramètres CSV au format américain (dates au format MM/DD/YYYY et libellés en USD).
- Analyse les transactions d'achat/vente, les paiements de dividendes, les réinvestissements (les lignes de liquidités et d'actions d'un dividende réinvesti) et les intérêts créditeurs.
- **Wire Funds**, **MoneyLink Transfer** et **Internal Transfer** deviennent un dépôt ou un retrait selon le signe du champ **Amount** ; **Wire Sent** est un retrait.
- **Advisor Fee** et **ADR Mgmt Fee** deviennent des frais ; **Foreign Tax Paid** devient un impôt.
- Une ligne de dividende sans ticker (par exemple provenant d'un fonds monétaire) est importée comme un intérêt, avec un avertissement.
- Les opérations sur titres (Stock Split, Reverse Split, Stock Merger, Name Change, Spin-Off, Journaled Shares, Conversion, Stock Div Dist) sont importées comme des ajustements étiquetés `corporate-action` ; une ligne dont la quantité est 0 est laissée de côté et listée dans le même type d'avertissement.
- Une valeur **Fees & Comm** non nulle est importée comme une ligne de frais distincte.

## ⚠️ Limites {: #limits }

- **La commission est comptée deux fois.** Le champ **Amount** d'un achat ou d'une vente inclut déjà la valeur **Fees & Comm**, et cette valeur est également importée comme une ligne **Frais** distincte. Tant que LibreFolio ne relie pas les deux, votre liquidité se retrouve inférieure à celle de Schwab du montant de ces commissions. Après l'import, supprimez les lignes **Frais**, ou retirez la commission du montant de chaque transaction et conservez les frais, [liés à la transaction](../form.md#linked-charges).

## 🔗 Référence développeur

→ [Fournisseur Charles Schwab — Détails d'implémentation](../../../developer/backend/brim/providers_list.md)
