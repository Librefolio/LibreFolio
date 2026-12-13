# <img src="https://www.centralbank.go.ke/wp-content/uploads/2016/09/NewLogoCBK-150x150.png" alt="" width="32"> Central Bank of Kenya (CBK)

Le fournisseur **Central Bank of Kenya (CBK)** récupère les taux de change quotidiens publiés par la banque centrale du Kenya, cotés par rapport au shilling kényan (KES), avec un historique remontant à 2004. Outre les principales devises, il fournit les shillings ougandais et tanzaniens ainsi que les francs rwandais et burundais.

## 📊 Fonctionnalités

- ✅ **Cours actuel** : taux quotidien, jours ouvrés kényans
- ✅ **Historique** : quotidien depuis le 2 novembre 2004
- ❌ **Recherche** : aucune recherche d'actifs (taux de change uniquement)

## 🔧 Spécifications

- **Devise de base** : KES 🇰🇪
- **Fréquence de mise à jour** : chaque jour ouvré kényan
- **Clé API** : non requise

## 💰 Devises prises en charge

Une liste fixe de 21 devises, toutes cotées par rapport au KES :

- **Principales** : USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺
- **Nordiques** : SEK 🇸🇪, NOK 🇳🇴, DKK 🇩🇰
- **Asie et Moyen-Orient** : CNY 🇨🇳, HKD 🇭🇰, SGD 🇸🇬, INR 🇮🇳, SAR 🇸🇦, AED 🇦🇪
- **Afrique** : ZAR 🇿🇦, UGX 🇺🇬, TZS 🇹🇿, RWF 🇷🇼, BIF 🇧🇮

## 📝 Remarques importantes

- **Format des cotations** : la plupart des taux sont exprimés en shillings pour une unité de la devise étrangère (par exemple 1 USD = 129,99 KES le 19 novembre 2026) ; le yen est coté pour 100 yens ; les shillings ougandais et tanzaniens ainsi que les francs rwandais et burundais sont cotés dans l'autre sens, en unités pour un shilling kényan (1 KES = 32,27 UGX). LibreFolio normalise le taux en arrière-plan.
- **La méthode a changé en janvier 2024** : depuis le 5 janvier 2024, le taux est une moyenne pondérée des transactions entre banques ; auparavant, il correspondait à la moyenne des taux d'achat et de vente des principaux cambistes à l'ouverture. Un graphique autour de cette date peut montrer un léger saut.
- **Deux décimales** : depuis 2026, la banque publie deux décimales. Pour une devise de faible valeur par rapport au shilling, cela manque de précision : la roupie indienne vaut 1,39 KES, donc chaque incrément représente environ 0,7 %.
- **Source non documentée** : les taux proviennent des données qui alimentent les pages web de la banque ; ces données ne sont pas documentées et peuvent changer sans préavis. Si ces données changent, la mise à jour échoue avec une erreur explicite au lieu d'enregistrer des valeurs erronées. Les routes qui utilisent CBK affichent une note ⚠️ à ce sujet.
- **Données irrégulières** : certains jours, la banque répertorie une devise deux fois avec deux taux différents. LibreFolio écarte ce jour-là pour cette devise plutôt que de deviner. Quelques anciennes lignes contiennent les taux d'un autre jour (deux lignes antérieures à novembre 2004, une datant d'un dimanche de 2015) : LibreFolio les écarte également.
- **Source et conditions** : aucune condition d'utilisation n'a été trouvée sur le site de la banque. LibreFolio télécharge les taux uniquement pour votre propre instance. La description du fournisseur indique la source : « Source : Central Bank of Kenya ».
