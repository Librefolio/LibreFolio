# <img src="https://crypto.com/favicon.ico" alt=""> Crypto.com

!!! warning "Bêta — retours bienvenus"

    Ce plugin a été écrit à partir des **fichiers d'exemple** et est actuellement en **bêta**. Nous serons ravis de recevoir tout retour pour l'améliorer ou pour mettre à jour la documentation sur la façon d'obtenir l'export.

## 📥 Comment Exporter

Exportez l'historique de vos transactions au format **CSV** depuis Crypto.com et importez-le dans LibreFolio. Pour la procédure pas à pas, consultez le **[Guide d'Importation](how-to/index.md)**.

## 📝 Notes

- Écrit à partir des fichiers d'exemple — certains cas limites peuvent ne pas encore être couverts.
- Les **récompenses versées dans un actif crypto** (récompenses de staking, intérêts Crypto Earn, cashback de la carte) sont importées comme des transactions **Récompense** :
  les unités que vous avez reçues, sans trésorerie, à la valeur de la colonne `Native Amount`, dans la `Native Currency`.
  Cette valeur est à la fois leur coût d'achat et votre revenu. Une récompense versée en monnaie fiat est importée comme des intérêts.
- Seuls les achats, les ventes et les récompenses sont importés. Un transfert entre votre App wallet et l'Exchange, et un lockup, déplacent
  vos propres cryptomonnaies à l'intérieur de Crypto.com : ils sont laissés de côté sans avertissement. Toute autre ligne (swaps, échanges, dépôts,
  recharges de la carte…) n'est pas importée et figure dans un avertissement avec un lien pour ouvrir une issue sur GitHub.
- Une récompense qui indique une valeur mais aucun montant de crypto à créditer n'est **pas importée** : un avertissement nomme sa ligne, sa date et sa valeur,
  pour que vous puissiez l'ajouter à la main si vous l'avez reçue.
- Vous avez trouvé un problème ou souhaitez documenter les étapes d'export ? [Ouvrez un rapport](../../../community/contribute.md) — les contributions sont les bienvenues !

??? info "Données d'une version antérieure"

    Les récompenses en crypto importées par une version antérieure sont des transactions **Ajustement**. Importer à nouveau leur fichier marque
    chaque récompense comme doublon probable de cette ligne, et la laisse décochée : rien n'est compté deux fois.
