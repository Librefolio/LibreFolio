# <img src="https://cpx.cbc.gov.tw/favicon.ico" alt="" width="32"> Banque centrale de la République de Chine (Taïwan) (CBC)

Le fournisseur **Banque centrale de la République de Chine (Taïwan) (CBC)** récupère le taux de clôture interbancaire du dollar américain face au nouveau dollar taïwanais (TWD), publié par la banque centrale de Taïwan le jour même, avec un historique remontant à 2008.

## 📊 Capacités

- ✅ **Prix actuel** : taux quotidien, publié l'après-midi même
- ✅ **Historique** : depuis le 2 janvier 2008
- ❌ **Recherche** : pas de recherche d'actif (taux de change uniquement)

## 🔧 Spécifications

- **Devise de base** : TWD 🇹🇼
- **Fréquence de mise à jour** : chaque jour ouvré à Taïwan, entre 16 h et 17 h (heure de Taïwan)
- **Clé API** : non requise (données ouvertes publiques)

## 💰 Devises prises en charge

- **USD** 🇺🇸 uniquement

Le tableau des autres devises de la banque est publié avec environ deux semaines de retard, c'est pourquoi LibreFolio ne l'utilise pas : la Banca d'Italia (BDI) publie ces devises chaque jour.

## 📝 Remarques importantes

- **Format des cotations** : les taux sont exprimés en nouveaux dollars taïwanais pour un dollar américain (par ex. 1 USD = 32,942 TWD le 19 novembre 2026). LibreFolio normalise le taux en coulisses.
- **Quel taux** : le taux de clôture interbancaire du jour, provenant de Taipei Forex Inc. Les routes qui utilisent CBC affichent ce taux dans une note ℹ️.
- **Jours fériés** : aucun taux le week-end et les jours fériés taïwanais.
- **Source et licence** : les données sont ouvertes, sous la licence Open Government Data de Taïwan, qui demande de citer la source. La description du fournisseur le fait : « Source : Central Bank of the Republic of China (Taiwan) ».
