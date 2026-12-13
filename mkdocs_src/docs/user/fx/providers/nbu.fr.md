# <img src="https://bank.gov.ua/frontend/icon/favicon-32x32.png" alt=""> Banque nationale d'Ukraine (NBU)

Le fournisseur **Banque nationale d'Ukraine (NBU)** récupère les taux de change officiels quotidiens de la Banque nationale d'Ukraine, cotés par rapport à la hryvnia ukrainienne (UAH). Outre les principales devises, il couvre plusieurs devises d'Asie centrale, du Caucase, d'Europe de l'Est, du Moyen-Orient et d'Afrique du Nord que la BCE ne publie pas.

## 📊 Fonctionnalités

- ✅ **Cours actuel** : taux de change officiel mis à jour quotidiennement
- ✅ **Historique** : depuis le 2 septembre 1996, premier jour de la hryvnia
- ❌ **Recherche** : pas de recherche d'actifs (taux de change uniquement)

## 🔧 Spécifications

- **Devise de base** : UAH 🇺🇦
- **Fréquence de mise à jour** : tous les jours, week-ends et jours fériés inclus (voir ci-dessous)
- **Clé API** : non requise (données ouvertes publiques)

## 💰 Devises prises en charge

La Banque nationale d'Ukraine publie les taux d'environ 41 devises. LibreFolio lit la liste auprès de la banque et suit donc ce que la banque publie. Parmi elles :

- **Principales** : USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺, NZD 🇳🇿
- **Européennes/régionales** : SEK 🇸🇪, NOK 🇳🇴, DKK 🇩🇰, PLN 🇵🇱, CZK 🇨🇿, HUF 🇭🇺, RON 🇷🇴, TRY 🇹🇷
- **Mondiales/émergentes** : CNY 🇨🇳, HKD 🇭🇰, SGD 🇸🇬, KRW 🇰🇷, INR 🇮🇳, IDR 🇮🇩, ILS 🇮🇱, MYR 🇲🇾, THB 🇹🇭, MXN 🇲🇽, ZAR 🇿🇦, DZD 🇩🇿
- **Non publiées par la BCE** : KZT 🇰🇿 (tenge kazakh), GEL 🇬🇪 (lari géorgien), AZN 🇦🇿 (manat azerbaïdjanais), MDL 🇲🇩 (leu moldave), RSD 🇷🇸 (dinar serbe), EGP 🇪🇬 (livre égyptienne), LBP 🇱🇧 (livre libanaise), TND 🇹🇳 (dinar tunisien), SAR 🇸🇦 (riyal saoudien), AED 🇦🇪 (dirham des Émirats arabes unis), BDT 🇧🇩 (taka bangladais), VND 🇻🇳 (dong vietnamien)

Le DTS (XDR) du FMI, son unité de compte (un panier de devises : USD, EUR, CNY, JPY et GBP), est proposé comme n'importe quelle autre devise. L'or, l'argent, le platine et le palladium, que la banque répertorie également, ne sont pas proposés : ce ne sont pas des devises.

## 📅 Un taux pour chaque jour

La banque fixe ses taux les jours ouvrés, et chaque taux est valable **à partir du lendemain**. Ainsi, le taux que LibreFolio affiche pour un lundi est celui que la banque a fixé le vendredi précédent. LibreFolio enregistre chaque taux sous le jour où il est valable, comme le fait la banque.

Pendant les week-ends et les jours fériés, la banque ne fixe pas de nouveau taux : elle reprend le dernier. Le taux fixé le vendredi est donc valable le samedi, le dimanche et le lundi :

| Jour où le taux est valable | Jour où la banque l'a fixé |
|-----------------------|---------------------|
| Vendredi | Jeudi |
| Samedi | Vendredi |
| Dimanche | Vendredi |
| Lundi | Vendredi |
| Mardi | Lundi |

La banque publie le taux du lendemain dès l'après-midi. LibreFolio ne l'enregistre pas encore : une synchronisation effectuée à partir de ce jour-là le récupère auprès de la banque.

## 📝 Notes importantes

- **Format des cotations** : les taux sont exprimés en UAH par unité de devise étrangère. Pour certaines devises, la banque cote plus d'une unité (par ex. 10 JPY = 2,84 UAH) : LibreFolio les convertit en une unité et normalise le taux de façon transparente.
- **Jour de validité** : les routes qui utilisent la NBU affichent la règle de datation exposée ci-dessus sous la forme d'une note ℹ️.
- **Source** : les conditions d'utilisation de la banque demandent de mentionner la source de ses données. La description du fournisseur le fait : « Source : Banque nationale d'Ukraine (bank.gov.ua) ».
- **Historique** : les taux commencent le 2 septembre 1996. Les valeurs antérieures étaient en karbovanets, la devise qui précédait la hryvnia, et ne sont pas téléchargées.
