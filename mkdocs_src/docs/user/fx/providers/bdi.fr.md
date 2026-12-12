# ![](../../../static/icons/fx/bdi.png) Banca d'Italia (BDI)

Le fournisseur **Banca d'Italia (BDI)** récupère les taux de change quotidiens que la Banca d'Italia publie pour environ 150 devises, cotés par rapport à l'euro (EUR). Il couvre presque toutes les devises du monde ; ainsi, une devise qu'aucun autre fournisseur de LibreFolio ne propose, comme le naira nigérian ou le shilling kényan, atteint l'euro en une seule étape.

## 📊 Capacités

- ✅ **Cours actuel** : taux quotidien, mis à jour chaque jour ouvrable en Italie
- ✅ **Historique** : depuis le 4 janvier 1999, premier jour de la série euro
- ❌ **Recherche** : aucune recherche d'actifs (taux de change uniquement)

## 🔧 Spécifications

- **Devise de base** : EUR 🇪🇺
- **Fréquence de mise à jour** : chaque jour ouvrable en Italie
- **Clé API** : non requise (données publiques)

## 💰 Devises prises en charge

La Banca d'Italia publie des taux pour environ 150 devises. LibreFolio lit la liste auprès de la banque et suit donc ce que celle-ci publie. Parmi elles :

- **Principales** : USD 🇺🇸, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺, NZD 🇳🇿, CNY 🇨🇳
- **Afrique** : NGN 🇳🇬 (naira nigérian), KES 🇰🇪 (shilling kényan), GHS 🇬🇭 (cedi ghanéen), EGP 🇪🇬 (livre égyptienne), UGX 🇺🇬 (shilling ougandais), MAD 🇲🇦, ZAR 🇿🇦, XOF et XAF (francs CFA)
- **Asie et Moyen-Orient** : VND 🇻🇳 (dong vietnamien), PKR 🇵🇰 (roupie pakistanaise), BDT 🇧🇩, LKR 🇱🇰, AED 🇦🇪, SAR 🇸🇦, INR 🇮🇳, IDR 🇮🇩
- **Amérique latine et Caraïbes** : DOP 🇩🇴 (peso dominicain), PEN 🇵🇪, COP 🇨🇴, CLP 🇨🇱, ARS 🇦🇷, BRL 🇧🇷, MXN 🇲🇽

Le naira, les shillings, le cedi, le dong, la roupie pakistanaise et le peso dominicain, entre autres, ne sont pas publiés par la BCE.

Les devises dont la banque a suspendu le taux (au 16 novembre 2026 : le rouble biélorusse, le rial iranien, le won nord-coréen et le rouble russe) ne sont pas proposées. Le SDR (XDR) du FMI, que la banque répertorie également, est proposé comme n'importe quelle autre devise : c'est l'unité de compte du FMI, un panier de USD, EUR, CNY, JPY et GBP, et non une matière première.

## 📝 Remarques importantes

- **Format des cotations** : les taux sont exprimés en unités de devise étrangère par euro (par ex. 1 EUR = 1498,5186 NGN le 13 novembre 2026). LibreFolio normalise le taux en arrière-plan.
- **Taux indicatifs** : la Banca d'Italia publie ces taux à titre indicatif, et non comme un indice de référence. Pour les principales devises, il s'agit des taux de référence de la BCE ; pour les autres, la banque les calcule, et pour certaines devises dont le taux est fixé par leur gouvernement, la valeur peut refléter le taux officiel de la veille. Les routes qui utilisent BDI affichent une note ⚠️ à ce sujet.
- **Pour votre usage personnel** : les taux sont téléchargés par votre instance LibreFolio et conservés pour vous.
- **Jours fériés** : aucun taux n'est publié le week-end ni les jours fériés en Italie.
- **Historique** : les taux commencent le 4 janvier 1999. Une première synchronisation de l'historique complet prend quelques secondes par devise.
- **Source** : la description du fournisseur indique la Banca d'Italia comme source de ses taux : « Source : Banca d'Italia ».
