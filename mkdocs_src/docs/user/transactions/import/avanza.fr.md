# <img src="https://avanza.se/favicon.ico" alt=""> Avanza

!!! warning "Bêta — retours bienvenus"

    Ce plugin a été écrit à partir des **fichiers d'exemple** et est actuellement en **bêta**. Nous serons ravis de recevoir tout retour pour l'améliorer ou pour mettre à jour la documentation sur la façon d'obtenir l'export.

## 📥 Comment Exporter

Exportez l'historique de vos transactions au format **CSV** depuis Avanza et importez-le dans LibreFolio. Pour la procédure pas à pas, consultez le **[Guide d'Importation](how-to/index.md)**.

## 📝 Notes

- Des frais qu'Avanza restitue (une ligne **Övrigt** «Återbetalning … avgift» au montant positif) sont un **Intérêt**, décrit *Fee refund*, et une note les liste. Toute autre ligne **Övrigt** est laissée de côté, avec un avertissement.
- Une ligne avec un montant et sans devise est laissée de côté, avec un avertissement : la devise n'est jamais devinée.
- Écrit à partir des fichiers d'exemple — certains cas limites peuvent ne pas encore être couverts.
- Une ligne dont le montant a le mauvais signe pour son type (une vente ou un dividende qui retire de l'argent, un achat qui en apporte) est laissée de côté, avec un avertissement : le signe n'est jamais inversé. Saisissez-la à la main.
- Vous avez trouvé un problème ou souhaitez documenter les étapes d'export ? [Ouvrez un rapport](../../../community/contribute.md) — les contributions sont les bienvenues !
