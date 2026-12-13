# <img src="https://www.google.com/s2/favicons?domain=delta.app&amp;sz=64" alt=""> Delta

!!! warning "Bêta — retours de la communauté bienvenus"

    Ce plugin a été construit à partir de **fichiers d'export d'exemple** et se trouve actuellement en **bêta**. Nous serons ravis de recevoir tout signalement permettant de l'améliorer ou de mettre à jour la documentation sur la façon d'obtenir l'export.

## 📥 Comment exporter

Exportez votre historique de transactions au format **CSV** depuis Delta et téléversez-le dans LibreFolio. Pour la procédure d'importation pas à pas, consultez le **[Guide d'importation](how-to/index.md)**.

## 📝 Notes

- Construit à partir d'exports d'exemple — certains cas limites peuvent ne pas encore être couverts.
- Des frais payés en monnaie (EUR, USD…) sont des **Frais** [liés](../form.md#linked-charges) à l'achat, à la vente, au dépôt,
  au retrait ou au dividende de la ligne correspondante. Lors d'un échange d'une cryptomonnaie contre une autre, ou d'un transfert de cryptomonnaie, ils restent des **Frais** distincts,
  non liés. Des frais payés en cryptomonnaie sont importés comme un **Ajustement** qui retire cette cryptomonnaie.
- Un échange d'une cryptomonnaie contre une autre est importé comme un seul **Ajustement** sur la cryptomonnaie achetée ou vendue ; l'autre volet de
  l'échange n'est **pas importé**, et un avertissement vous en informe. Vérifiez ces lignes après l'importation.
- Les lignes de type **TRANSFER** sont ignorées. Les lignes dont la date, le montant ou l'actif sont invalides, ou dont le type est inconnu, sont
  également ignorées. Chaque ligne ignorée est signalée dans les avertissements d'importation.
- Vous avez trouvé un problème ou vous souhaitez documenter les étapes d'export ? [Ouvrez un signalement](../../../community/contribute.md) — les contributions sont les bienvenues !
