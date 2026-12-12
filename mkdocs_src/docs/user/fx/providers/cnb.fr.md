# <img src="https://www.cnb.cz/export/system/modules/org.opencms.apollo/resources/img/favicon_120.png" alt="" width="32"> Banque nationale tchèque (CNB)

Le fournisseur **Banque nationale tchèque (CNB)** récupère le fixing des taux de change de la banque centrale tchèque, coté contre la couronne tchèque (CZK). Outre les principales devises, il constitue une source quotidienne pour les devises d'Europe centrale, comme le forint hongrois, le zloty polonais et le leu roumain, avec un historique remontant à 1991.

## 📊 Fonctionnalités

- ✅ **Cours actuel** : fixing quotidien, mis à jour chaque jour ouvré tchèque
- ✅ **Historique** : depuis 1991
- ❌ **Recherche** : pas de recherche d'actifs (taux de change uniquement)

## 🔧 Spécifications

- **Devise de base** : CZK 🇨🇿
- **Fréquence de mise à jour** : chaque jour ouvré tchèque, vers 14 h 30, heure de Prague
- **Clé API** : non requise (fichiers publics)

## 💰 Devises prises en charge

La CNB publie le fixing d'environ 30 devises. LibreFolio lit la liste auprès de la banque et suit donc ce que la banque publie. Parmi elles :

- **Principales** : USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, AUD 🇦🇺, CAD 🇨🇦, NZD 🇳🇿
- **Européennes/Régionales** : HUF 🇭🇺, PLN 🇵🇱, RON 🇷🇴, DKK 🇩🇰, SEK 🇸🇪, NOK 🇳🇴, ISK 🇮🇸, TRY 🇹🇷
- **Mondiales / Émergentes** : CNY 🇨🇳, HKD 🇭🇰, SGD 🇸🇬, KRW 🇰🇷, INR 🇮🇳, IDR 🇮🇩, MYR 🇲🇾, PHP 🇵🇭, THB 🇹🇭, ILS 🇮🇱, BRL 🇧🇷, MXN 🇲🇽, ZAR 🇿🇦
- **Autres** : XDR (le droit de tirage spécial du FMI)

Les « autres devises » de la banque, publiées une fois par mois, ne sont pas proposées : la Banca d'Italia (BDI) les publie chaque jour.

## 📝 Notes importantes

- **Format des cotations** : les taux sont exprimés en CZK par unité de la devise étrangère (par ex. 1 USD = 22,219 CZK le 19 novembre 2026). La banque cote certaines devises pour 100 ou 1 000 unités ; LibreFolio effectue la division pour vous.
- **Jours de fixing uniquement** : le fixing est déclaré les jours ouvrés tchèques et reste valable jusqu'au fixing suivant. LibreFolio n'enregistre que les jours de fixing, tels que la banque les liste. Les routes qui utilisent la CNB affichent cette information sous forme de note ℹ️.
- **Petites unités** : certaines devises ont trois décimales pour 100 ou 1 000 unités (1 000 IDR = 1,218 CZK), leurs taux évoluent donc par paliers pouvant atteindre environ 0,1 %.
- **Avant 1993** : jusqu'au 8 février 1993, les taux sont ceux de la couronne tchécoslovaque, que la couronne tchèque a remplacée à parité : l'historique se poursuit sans interruption.
- **Historique par devise** : l'historique de chaque devise débute à la date où la CNB a commencé à fixer son cours (par exemple le forint en 1997).
- **Source** : les conditions d'utilisation de la banque autorisent la réutilisation de ses données et demandent de mentionner la CNB comme source. La description du fournisseur le mentionne : « Source : la CNB ».
