# <img src="https://bitvavo.com/favicon-32x32.png?v=7ba51b544a17c10de8defa086df79917" alt=""> Bitvavo

!!! warning "Bêta — les retours de la communauté sont les bienvenus"

    Ce plugin a été développé à partir de **fichiers d'export d'exemple** et se trouve actuellement en **bêta**. Nous serons ravis de recevoir tout signalement permettant de l'améliorer ou de mettre à jour la documentation sur la façon d'obtenir l'export.

## 📥 Comment exporter

Exportez votre historique de transactions au format **CSV** depuis Bitvavo et importez-le dans LibreFolio. Pour la procédure d'importation pas à pas, consultez le **[Guide d'importation](how-to/index.md)**.

## 📝 Remarques

- Développé à partir d'exports d'exemple — certains cas particuliers peuvent ne pas encore être couverts.
- Les **récompenses de staking** (statut `Distributed`) sont importées comme transactions **Récompense** : les unités que vous avez reçues, sans liquidités.
  Le fichier ne leur attribue aucune valeur : dans l'espace de travail groupé, **Remplir depuis l'historique des prix** inscrit la clôture de l'actif
  ce jour-là, par unité, dans la devise du prix. Un jour sans prix enregistré vous reste à compléter ; les valeurs
  peuvent toujours être modifiées.
- Une ligne dont le montant a le mauvais signe pour son type (une vente ou un dividende qui retire de l'argent, un achat qui en apporte) est laissée de côté, avec un avertissement : le signe n'est jamais inversé. Saisissez-la à la main.
- Vous avez trouvé un problème ou vous souhaitez documenter les étapes d'export ? [Ouvrez un signalement](../../../community/contribute.md) — les contributions sont les bienvenues !

## ⚠️ Limites {: #limits }

- **Des frais en euros sont comptés deux fois.** Le montant d'un achat ou d'une vente (`Received / Paid Amount`) inclut déjà les frais, et les frais (`Fee amount`) sont également importés sous la forme d'une ligne **Frais** distincte. Tant que LibreFolio ne relie pas les deux, vos liquidités se retrouvent inférieures à celles de Bitvavo d'un montant égal à la somme de ces frais. Après l'importation, supprimez les lignes **Frais**, ou retirez les frais du montant de chaque transaction et conservez-les en les [liant à la transaction](../form.md#linked-charges).
