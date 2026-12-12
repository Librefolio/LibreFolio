# <img src="https://www.superfinanciera.gov.co/info/superfinancierav8/web/portal/img/favicon.png" alt="" width="32"> TRM Colombie (TRM)

Le fournisseur **TRM** récupère la « Tasa de Cambio Representativa del Mercado », le taux de change officiel colombien du dollar américain contre le peso colombien (COP), certifié par la Superintendencia Financiera de Colombia, avec un historique remontant à 1991.

## 📊 Fonctionnalités

- ✅ **Cours actuel** : une valeur pour chaque jour, publiée la veille
- ✅ **Historique** : depuis le 2 décembre 1991
- ❌ **Recherche** : aucune recherche d'actifs (taux de change uniquement)

## 🔧 Spécifications

- **Devise de base** : COP 🇨🇴
- **Fréquence de mise à jour** : chaque jour bancaire en Colombie, pour le jour suivant
- **Clé API** : non requise

## 💰 Devises prises en charge

- **USD** 🇺🇸 uniquement

## 📝 Notes importantes

- **Format des cotations** : les taux sont exprimés en pesos par dollar américain (par ex. 1 USD = 3316.70 COP le 14 novembre 2026). LibreFolio normalise le taux en interne.
- **Mode de calcul** : la TRM applicable à un jour donné provient des transactions au comptant du précédent jour bancaire colombien et est publiée la veille.
- **Chaque jour a une valeur** : les week-ends et jours fériés ont la TRM que la Superintendencia déclare valable pour ces jours, celle calculée le dernier jour bancaire précédent. LibreFolio l'enregistre pour chacun de ces jours. Les routes qui utilisent la TRM l'affichent sous forme de note ℹ️.
- **Source et licence** : les données proviennent du portail de données ouvertes de la Colombie (datos.gov.co) sous la licence Creative Commons Attribution-ShareAlike 4.0. La description du fournisseur indique la source : « Source : Superintendencia Financiera de Colombia ».
