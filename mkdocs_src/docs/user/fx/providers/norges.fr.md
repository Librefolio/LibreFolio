# <img src="https://www.norges-bank.no/Static/Favicons/favicon-32x32.png" alt=""> Norges Bank (NORGES)

Le fournisseur **Norges Bank (NORGES)** récupère les taux de change quotidiens de Norges Bank, la banque centrale de Norvège, cotés contre la couronne norvégienne (NOK). Outre les principales devises, il couvre plusieurs devises asiatiques et de marchés émergents que la BCE ne publie pas.

## 📊 Capacités

- ✅ **Prix actuel** : taux de référence mis à jour quotidiennement
- ✅ **Historique** : depuis 1980 pour les devises les plus anciennes (comme USD et JPY), depuis 1999 pour l'euro, plus tard pour les autres
- ❌ **Recherche** : pas de recherche d'actifs (taux de change uniquement)

## 🔧 Spécifications

- **Devise de base** : NOK 🇳🇴
- **Fréquence de mise à jour** : chaque jour ouvrable norvégien, vers 16:00 CET
- **Clé API** : non requise (données ouvertes publiques)

## 💰 Devises prises en charge

Norges Bank publie les taux d'environ 35 devises. LibreFolio lit la liste directement auprès de la banque, et suit donc ce que la banque publie. Parmi elles :

- **Principales** : USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺, NZD 🇳🇿
- **Européennes/Régionales** : SEK 🇸🇪, DKK 🇩🇰, ISK 🇮🇸, PLN 🇵🇱, CZK 🇨🇿, HUF 🇭🇺, RON 🇷🇴, TRY 🇹🇷
- **Mondiales / Émergentes** : CNY 🇨🇳, HKD 🇭🇰, SGD 🇸🇬, KRW 🇰🇷, INR 🇮🇳, IDR 🇮🇩, TWD 🇹🇼, ILS 🇮🇱, MYR 🇲🇾, PHP 🇵🇭, THB 🇹🇭, BRL 🇧🇷, MXN 🇲🇽, ZAR 🇿🇦
- **Non publiées par la BCE** : BDT 🇧🇩 (taka bangladais), BYN 🇧🇾 (rouble biélorusse), MMK 🇲🇲 (kyat birman), PKR 🇵🇰 (roupie pakistanaise), VND 🇻🇳 (dong vietnamien)

Les devises que la banque ne publie plus (comme le rouble russe, la kuna croate et le lev bulgare) ne sont pas proposées.

## 📝 Remarques importantes

- **Format des cotations** : les taux sont exprimés en NOK par unité de devise étrangère. Pour certaines devises, la banque cote 100 unités (par exemple 100 JPY = 5,98 NOK) : LibreFolio ramène la cotation à une unité et normalise le taux de manière transparente.
- **Taux indicatifs** : Norges Bank publie ses taux moyens à titre indicatif uniquement. Les routes qui utilisent NORGES affichent cette indication sous la forme d'une note ℹ️.
- **Licence** : Norges Bank publie ses données ouvertes sous la Licence norvégienne pour les données gouvernementales ouvertes (NLOD 2.0), qui autorise la réutilisation libre avec attribution.
- **Jours fériés** : aucun taux n'est publié le week-end ni pendant les jours fériés norvégiens.
