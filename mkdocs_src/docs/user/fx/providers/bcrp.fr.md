# <img src="https://estadisticas.bcrp.gob.pe/favicon.ico" alt="" width="32"> Banco Central de Reserva del Perú (BCRP)

Le fournisseur **Banco Central de Reserva del Perú (BCRP)** récupère le taux de change interbancaire du dollar américain publié par la banque centrale du Pérou, coté en soles péruviens (PEN), avec un historique remontant à 1997.

## 📊 Capacités

- ✅ **Cours actuel** : taux quotidien, publié avec un à trois jours de retard
- ✅ **Historique** : depuis le 2 janvier 1997
- ❌ **Recherche** : pas de recherche d'actifs (taux de change uniquement)

## 🔧 Spécifications

- **Devise de base** : PEN 🇵🇪
- **Fréquence de mise à jour** : chaque jour ouvrable péruvien ; publication avec un à trois jours de retard
- **Clé API** : non requise

## 💰 Devises prises en charge

- **USD** 🇺🇸 uniquement : le taux interbancaire, côté vendeur

La banque publie également un taux pour l'euro, que LibreFolio n'utilise pas : ce taux ne suit pas les taux de référence (entre le 5 et le 12 novembre 2026, il était supérieur de 2 % à 6 % au taux croisé dollar américain × EUR/USD).

## 📝 Remarques importantes

- **Format des cotations** : les taux sont exprimés en soles par dollar américain (par ex. 1 USD = 3.4162 PEN le 10 novembre 2026). LibreFolio normalise le taux en arrière-plan.
- **Quel taux** : la moyenne des ventes interbancaires de dollars américains du jour. Les routes qui utilisent le BCRP l'affichent sous forme de note ℹ️.
- **Délai** : la banque publie les données de chaque jour avec un à trois jours de retard. D'ici là, la donnée du jour n'a pas de valeur ; elle est ajoutée lors d'une mise à jour ultérieure.
- **Jours fériés** : aucun taux les jours fériés péruviens.
- **Source** : les conditions d'utilisation de la banque autorisent la réutilisation de ses statistiques à condition que la source soit citée. La description du fournisseur le fait : « Source : BCRP (BCRPData) ».
