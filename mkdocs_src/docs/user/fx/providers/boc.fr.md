# <img src="https://www.bankofcanada.ca/wp-content/themes/ews-build-2024/img/favicon/favicon-32x32.png" alt=""> Banque du Canada (BOC)

Le fournisseur **Banque du Canada (BOC)** récupère les taux de change moyens quotidiens de la Banque du Canada, cotés par rapport au dollar canadien (CAD). Outre les principales devises, il constitue une source secondaire utile pour les devises d'Amérique latine et d'Asie telles que le peso mexicain, le réal brésilien, la roupie indienne et le nouveau dollar taïwanais, et il couvre le sol péruvien, que la BCE ne publie pas.

## 📊 Fonctionnalités

- ✅ **Cours actuel** : taux moyen quotidien, mis à jour chaque jour ouvrable canadien
- ✅ **Historique** : depuis le 3 janvier 2017
- ❌ **Recherche** : aucune recherche d'actifs (taux FX uniquement)

## 🔧 Spécifications

- **Devise de base** : CAD 🇨🇦
- **Fréquence de mise à jour** : chaque jour ouvrable canadien, d'ici 16 h 30 ET
- **Clé API** : non requise (données ouvertes publiques)

## 💰 Devises prises en charge

La Banque du Canada publie les taux d'environ 24 devises. LibreFolio lit la liste auprès de la banque et suit donc ce que la banque publie. Parmi elles :

- **Principales** : USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, AUD 🇦🇺, NZD 🇳🇿
- **Européennes/régionales** : SEK 🇸🇪, NOK 🇳🇴, PLN 🇵🇱, TRY 🇹🇷
- **Mondiales / émergentes** : CNY 🇨🇳, HKD 🇭🇰, SGD 🇸🇬, KRW 🇰🇷, INR 🇮🇳, IDR 🇮🇩, TWD 🇹🇼, MYR 🇲🇾, THB 🇹🇭, BRL 🇧🇷, MXN 🇲🇽, ZAR 🇿🇦
- **Non publiées par la BCE** : PEN 🇵🇪 (sol péruvien)

Les devises que la banque ne publie plus (comme le dong vietnamien, le rouble russe et le riyal saoudien) ne sont pas proposées.

## 📝 Remarques importantes

- **Format des cotations** : les taux sont exprimés en CAD par unité de devise étrangère (par ex. 1 USD = 1,4257 CAD le 13 novembre 2026). LibreFolio normalise le taux en interne.
- **Taux indicatifs** : la Banque du Canada publie des moyennes quotidiennes à titre indicatif, et non comme indice de référence pour les transactions. Les routes qui utilisent BOC affichent cette information, avec l'arrondi des IDR et KRW ci-dessous, sous forme de note ⚠️.
- **Peu de décimales pour certaines devises** : la banque publie la roupie indonésienne et le won sud-coréen avec peu de décimales (1 IDR = 0,000078 CAD). Leurs taux BOC sont donc arrondis, avec un écart pouvant atteindre environ 1 % pour la roupie.
- **Jours fériés** : aucun taux n'est publié le week-end ni les jours fériés canadiens (par exemple le 11 novembre, jour du Souvenir).
- **Historique** : les taux commencent le 3 janvier 2017. Les anciens taux de midi de la banque constituent une série différente, calculée autrement, et ne sont pas téléchargés.
- **Source** : les conditions d'utilisation de la banque demandent de citer la Banque du Canada comme source de ses données. La description du fournisseur le fait : « Source : Banque du Canada ».
