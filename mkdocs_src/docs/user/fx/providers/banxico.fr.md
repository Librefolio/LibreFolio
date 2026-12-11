# <img src="https://www.banxico.org.mx/favicon.ico" alt=""> Banco de México (BANXICO)

Le fournisseur **Banco de México (BANXICO)** récupère les taux de change officiels de la banque centrale du Mexique, cotés contre le peso mexicain (MXN). Sa valeur principale est le **FIX**, le taux officiel dollar américain / peso utilisé au Mexique, avec un historique remontant à 1991. Ce fournisseur nécessite un jeton API gratuit, à demander à la banque : [voir ci-dessous](#token).

## 📊 Fonctionnalités

- ✅ **Cours actuel** : taux quotidien, mis à jour à chaque jour ouvrable bancaire au Mexique
- ✅ **Historique** : USD depuis le 12 novembre 1991 ; EUR, JPY, GBP, CNY et le DTS (droit de tirage spécial) depuis le 31 juillet 2018
- ❌ **Recherche** : pas de recherche d’actifs (taux de change uniquement)

## 🔧 Spécifications

- **Devise de base** : MXN 🇲🇽
- **Fréquence de mise à jour** : à chaque jour ouvrable bancaire au Mexique ; le FIX est déterminé à 12 h 00, heure de Mexico
- **Jeton API** : obligatoire (gratuit) : [Obtenir le jeton API](#token)

## 💰 Devises prises en charge

Une liste fixe de six devises, toutes cotées contre le MXN :

- **USD** 🇺🇸 : le **FIX** officiel, depuis 1991
- **EUR** 🇪🇺, **JPY** 🇯🇵, **GBP** 🇬🇧, **CNY** 🇨🇳 et **DTS** (le droit de tirage spécial du FMI) : cotations quotidiennes, depuis 2018

## 📝 Remarques importantes

- **Format des cotations** : les taux sont exprimés en MXN pour une unité de devise étrangère. LibreFolio normalise le taux en arrière-plan.
- **Quel taux du dollar** : l’USD correspond au FIX, déterminé à 12 h 00, heure de Mexico, à chaque jour ouvrable bancaire au Mexique et daté de ce jour, et non du jour où le Diario Oficial (DOF) le publie. Les routes qui utilisent BANXICO affichent cela sous forme de note ℹ️.
- **Incrément du JPY** : le yen est publié avec quatre décimales (par exemple 0,1160 MXN), si bien que son taux évolue par pas d’environ 0,1 %.
- **Jours fériés** : aucun taux les jours fériés bancaires au Mexique.
- **Source** : les conditions d’utilisation de la banque (« Salvedad de uso ») autorisent la réutilisation de ses données si la source et l’adresse web de la banque sont citées. La description du fournisseur le fait : « Source : Banco de México (banxico.org.mx) ».

## 🔑 Obtenir le jeton API {: #token }

Le service de données de la banque demande un jeton, et celui-ci est gratuit.

1. Ouvrez la page de jeton de la banque : [banxico.org.mx/SieAPIRest/service/v1/token](https://www.banxico.org.mx/SieAPIRest/service/v1/token).
2. Sous « Solicitar token », saisissez le code de sécurité de l’image et demandez le jeton : la page l’affiche, une chaîne de 64 caractères. Gardez-le privé : il vous appartient.
3. Un **administrateur** de votre LibreFolio le définit, de l’une des deux manières suivantes :
    - dans les paramètres de plugin de l’instance, pour le fournisseur FX **BANXICO**, le champ **Jeton API** ;
    - ou avec la variable d’environnement `LIBREFOLIO_PLUGIN_FX_BANXICO_TOKEN`, qui **verrouille** alors le champ.

   Fonctionnement des paramètres de plugin et des variables : [Paramètres de plugin](../../settings/plugins/index.md) (manuel utilisateur) et [Paramètres de plugin](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings) (administrateur). Le jeton est un [secret](../../settings/plugins/secrets.md#secrets).

Tant que le jeton n’est pas défini, BANXICO est [à configurer](../../settings/plugins/status.md#configured) : dans la fenêtre de route d’une paire
(par exemple MXN → USD), sa route est grisée, et un clic dessus indique que le jeton API de Banxico est manquant ; le
bouton **Configurer** (visible pour un administrateur) y ouvre le même champ **Jeton API**. La synchronisation n’appelle pas la banque.

La banque limite chaque jeton à 200 requêtes toutes les 5 minutes et 10 000 par jour ; LibreFolio effectue une requête par mise à jour, bien en dessous de cette limite.
