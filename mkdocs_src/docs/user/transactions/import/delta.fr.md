# <img src="https://www.google.com/s2/favicons?domain=delta.app&amp;sz=64" alt=""> Delta

!!! warning "Bêta — retours bienvenus"

    Ce plugin a été écrit à partir des **fichiers d'exemple** et est actuellement en **bêta**. Nous serons ravis de recevoir tout retour pour l'améliorer ou pour mettre à jour la documentation sur la façon d'obtenir l'export.

## 📥 Comment Exporter

Exportez l'historique de vos transactions au format **CSV** depuis Delta et importez-le dans LibreFolio. Pour la procédure pas à pas, consultez le **[Guide d'Importation](how-to/index.md)**.

## 📝 Notes

- Écrit à partir des fichiers d'exemple — certains cas limites peuvent ne pas encore être couverts.
- Des frais payés en argent (EUR, USD…) sont des **Frais** [liés](../form.md) à l'achat, à la vente, au dépôt, au
  retrait ou au dividende de leur ligne. Sur un échange d'une cryptomonnaie contre une autre, ou un transfert de cryptomonnaie, ils restent des **Frais**
  à part, non liés. Des frais payés en cryptomonnaie sont importés comme un **Ajustement** qui retire cette cryptomonnaie.
- Un échange d'une cryptomonnaie contre une autre est importé comme un seul **Ajustement** sur la cryptomonnaie achetée ou vendue ; l'autre jambe
  de l'échange **n'est pas importée**, et un avertissement vous le signale. Vérifiez ces lignes après l'import.
- Les lignes dont le sens est **TRANSFER** sont ignorées. Les lignes avec une date, un montant ou un actif invalide, ou avec un sens
  inconnu, sont ignorées aussi. Chaque ligne ignorée est signalée dans les avertissements d'import.
- Vous avez trouvé un problème ou souhaitez documenter les étapes d'export ? [Ouvrez un rapport](../../../community/contribute.md) — les contributions sont les bienvenues !
