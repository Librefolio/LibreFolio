# <img src="https://www.resbank.co.za/favicon.ico" alt="" width="32"> South African Reserve Bank (SARB)

Le fournisseur **South African Reserve Bank (SARB)** récupère les taux de change quotidiens de la banque centrale d'Afrique du Sud, cotés contre le rand sud-africain (ZAR). Outre les principales devises, il constitue une source quotidienne pour les devises d'Afrique australe et orientale, telles que le pula du Botswana, le shilling kényan, le kwacha malawite et le kwacha zambien, ainsi que le metical mozambicain.

## 📊 Capacités

- ✅ **Prix actuel** : taux quotidien, mis à jour chaque jour ouvrable sud-africain
- ✅ **Historique** : depuis 2010
- ❌ **Recherche** : pas de recherche d'actifs (taux de change uniquement)

## 🔧 Spécifications

- **Devise de base** : ZAR 🇿🇦
- **Fréquence de mise à jour** : chaque jour ouvrable sud-africain, après 10 h 30 environ (heure sud-africaine)
- **Clé API** : non requise

## 💰 Devises prises en charge

Une liste fixe de 25 devises, toutes cotées contre le ZAR :

- **Principales** : USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, AUD 🇦🇺, CAD 🇨🇦, NZD 🇳🇿
- **Européennes** : DKK 🇩🇰, NOK 🇳🇴, SEK 🇸🇪
- **Asie et Moyen-Orient** : CNY 🇨🇳, HKD 🇭🇰, INR 🇮🇳, ILS 🇮🇱, KRW 🇰🇷, TWD 🇹🇼, THB 🇹🇭
- **Afrique et Amérique latine** : BWP 🇧🇼, KES 🇰🇪, MWK 🇲🇼, MZN 🇲🇿, ZMW 🇿🇲, BRL 🇧🇷
- **Autres** : RUB 🇷🇺 (le taux publié par la SARB, roubles par rand)

## 📝 Notes importantes

- **Format des cotations** : la banque publie les taux USD, GBP et EUR en rands pour une unité (1 USD = 17,2532 ZAR le 19 novembre 2026), et les autres devises en unités pour un rand (1 ZAR = 0,0488 CHF). LibreFolio normalise le taux en arrière-plan.
- **Arrondi** : la banque publie quatre décimales ; les petites valeurs « par rand » sont donc arrondies, dans une proportion pouvant atteindre environ 0,1 % pour le franc suisse. Les routes qui utilisent la SARB l'indiquent par une note ⚠️.
- **Type de taux** : la moyenne pondérée des taux pratiqués par les banques à environ 10 h 30, heure sud-africaine, un taux par jour ouvrable. Aucun taux les week-ends ni les jours fériés sud-africains.
- **Historique** : LibreFolio télécharge les taux depuis 2010, afin que la première mise à jour de nombreuses devises reste dans la limite de temps de LibreFolio. Un historique plus ancien du rand est disponible auprès des fournisseurs ECB et Banca d'Italia.
- **Source et conditions** : les conditions de la banque n'autorisent ni la copie ni la redistribution de son contenu sans son consentement écrit. LibreFolio télécharge les taux uniquement pour votre propre instance. La description du fournisseur nomme la source : « Source : South African Reserve Bank ».
