# <img src="https://www.rabobank.com/static/msp/global-sites/rds/favicons/favicon-svg.svg" alt=""> Rabobank

!!! warning "Bêta — retours bienvenus"

    Ce plugin a été écrit à partir des **fichiers d'exemple** et est actuellement en **bêta**. Nous serons ravis de recevoir tout retour pour l'améliorer ou pour mettre à jour la documentation sur la façon d'obtenir l'export.

## 📥 Comment Exporter

Exportez l'historique de vos transactions au format **CSV** depuis Rabobank et importez-le dans LibreFolio. Pour la procédure pas à pas, consultez le **[Guide d'Importation](how-to/index.md)**.

## 📝 Notes

- Écrit à partir des fichiers d'exemple — certains cas limites peuvent ne pas encore être couverts.
- **Rente** est un **Intérêt** ; les intérêts qui vous sont débités (montant négatif) deviennent des **Frais**.
- **Dividendbelasting** (l'impôt retenu sur un dividende) est un **Impôt** [lié](../form.md#linked-charges) au dividende du même jour et du même ISIN. Si ce dividende n'existe pas, ou s'il y en a plusieurs, il reste un **Impôt** à part.
- Une ligne dont le montant a le mauvais signe pour son type (une vente ou un dividende qui retire de l'argent, un achat ou des frais qui en apportent) est laissée de côté, avec un avertissement : le signe n'est jamais inversé. Saisissez-la à la main.
- Vous avez trouvé un problème ou souhaitez documenter les étapes d'export ? [Ouvrez un rapport](../../../community/contribute.md) — les contributions sont les bienvenues !
