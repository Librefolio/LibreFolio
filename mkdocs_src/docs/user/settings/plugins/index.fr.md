# 🧩 Paramètres des plugins

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugins" alt="Paramètres des plugins">
</div>

L’onglet **Plugins** contient ce que demandent les sources de prix et de taux de change : la clé API d’une source de données payante, une région ou une préférence qui vous est propre. Ouvrez **Paramètres** (icône d’engrenage dans la barre latérale), puis l’onglet **Plugins**, après **Préférences** (sur téléphone, l’onglet avec l’icône de pièce de puzzle). Chaque utilisateur dispose de cet onglet ; ce que vous pouvez y modifier dépend du [propriétaire du paramètre](personal-and-instance.md#personal-and-instance). L’icône de livre en haut de l’onglet ouvre cette page.

Les plugins qui demandent quelque chose sont listés, ainsi que chaque plugin qui appelle un service externe, pour son bloc [Appels](calls.md#calls) : sous **Prix** pour les [fournisseurs de prix](../../assets/providers/index.md), **Taux de change** pour les [fournisseurs de taux de change](../../fx/providers/index.md) et **Imports** pour les [plugins d’import de courtier](../../transactions/import/index.md), chaque titre venant après l’icône de sa famille (un graphique à colonnes pour les prix, des pièces pour les taux de change) ; un titre ne correspondant à aucun plugin de ce type est omis.

Parmi les plugins fournis avec LibreFolio, **JustETF** et **Borsa Italiana** ont chacun une préférence de recherche personnelle (voir [Préférences de recherche](search-preferences.md#search-preferences)) ; d’autres plugins demandent autre chose : **CoinGecko** possède une carte de compte (clé API et plan) et quelques paramètres qui lui sont propres, et les fournisseurs de taux de change **Banxico** et **BOK** nécessitent chacun une clé (un jeton pour Banxico). Le plugin d’import **CSV générique** a un **Format des dates** personnel, l’ordre du jour, du mois et de l’année dans vos fichiers ([Format de date](../../transactions/import/generic-csv.md#day-month-order)). Les autres plugins qui appellent un service externe, comme **Yahoo Finance** et la plupart des banques centrales des taux de change, n’affichent que leur bloc **Appels**. Un plugin ajouté à votre installation peut en demander davantage. L’onglet comporte aussi un groupe **Outils**, pour les [Outils](../../tools/index.md) qui ont leurs propres paramètres ; aucun d’eux n’en a encore, vous ne le verrez donc pas aujourd’hui. Lorsqu’aucun plugin ne demande quoi que ce soit, l’onglet affiche *Aucun plugin installé ne demande de paramètres.*

---

## 📚 Dans cette section {: #in-this-section }

- **[🧾 Un plugin, un formulaire](form.md){: #form }** — [↩️ Revenir à la valeur par défaut](form.md#use-the-default){: #use-the-default }
- **[👥 Paramètres personnels et propres à l’instance](personal-and-instance.md){: #personal-and-instance }** — [🔒 Défini par le serveur](personal-and-instance.md#set-by-the-server){: #set-by-the-server }
- **[🔐 Secrets](secrets.md){: #secrets }**
- **[🚦 Configuré ou à configurer](status.md){: #configured }** — [⚠️ Quand un paramètre pose problème](status.md#problems){: #problems }
- **[📊 Appels et leurs limites](calls.md){: #calls }**
- **[🛠️ Configurer depuis un actif](configure.md){: #configure }**
- **[🔎 Préférences de recherche : JustETF et Borsa Italiana](search-preferences.md){: #search-preferences }** — [👑 La couronne dans les résultats JustETF](search-preferences.md#crown){: #crown }

---

## 🧭 Le menu {: #menu }

À gauche de l’onglet, comme dans **Paramètres globaux**, un menu choisit ce que la page affiche :

- **Tous**, chaque plugin une fois, sous sa famille (les cartes de paramètres partagés ne sont pas répétées ici : elles se trouvent sous **Partagés**, et un plugin qui en lit une y renvoie) ;
- **À configurer**, uniquement les plugins auxquels il manque encore quelque chose (il apparaît lorsqu’un plugin est concerné) ;
- une famille : **Prix**, **Taux FX**, **Imports** (les plugins d’import de courtier, avec l’icône Transactions), **Outils**,
  **Profil d’actif** et **Partagés** (une carte de paramètres partagée par plusieurs plugins, comme le
  [compte CoinGecko](../coingecko-key.md)).

Chaque entrée indique combien de plugins elle contient ; un point ambre marque une famille comportant un plugin à configurer. Sur téléphone, le menu correspond à la liste **Catégorie** au-dessus de la page. **Ouvrir**, sur la ligne des paramètres partagés d’un plugin, les affiche même lorsque le menu les masque.

### 🔎 Recherche {: #search }

Le champ **Rechercher des plugins ou des paramètres** au-dessus des cartes conserve les cartes qui contiennent **chaque mot** que vous saisissez, dans l’un de leurs textes : le nom et le code du plugin, sa description, ainsi que les noms et les descriptions de ses paramètres, dans la langue de la page. Les majuscules et les accents n’ont pas d’importance ; les mots doivent être écrits tels qu’ils sont (*gecko*, et non *geko*). Les nombres ne sont jamais recherchés : un décompte ou une limite n’est pas un mot.

- *swiss* trouve **Swiss National Bank**, dont la description l’indique (*svizzera* en italien) ;
- *gecko daily limit* ne trouve que la carte de compte **CoinGecko** : le plugin de prix CoinGecko n’a pas de limite qui lui soit propre.

Les nombres du menu suivent la recherche, et ses entrées restent (avec 0). Lorsque rien ne correspond, la page l’indique ; au sein d’un choix du menu, un lien effectue la recherche dans toutes les familles.

L’adresse de la page conserve le choix et la recherche, comme dans `…/settings/plugins?family=fx&q=swiss` : vous pouvez l’ajouter aux favoris ou l’envoyer, et **Retour** revient au choix précédent. Le lien de la fenêtre *à configurer* ouvre la page sur son plugin.

---

## 🔗 Voir aussi

- 🎛️ **[Préférences utilisateur](../preferences.md)** — Langue, devise de base, thème et guides
- ⚙️ **[Vue d’ensemble des paramètres](../index.md)** — Tous les onglets des paramètres
- 📡 **[justETF](../../assets/providers/justetf.md)** et 🇮🇹 **[Borsa Italiana](../../assets/providers/borsa-italiana.md)** — Les deux fournisseurs dotés d’une préférence de recherche
- 🔑 **[Obtenir et définir la clé CoinGecko](../coingecko-key.md)** — Un compte partagé : la clé utilisée par chaque plugin CoinGecko
- 🛠️ **[Paramètres des plugins pour les administrateurs](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings)** — Les variables serveur, la clé de l’instance et le chiffrement des secrets
- 🧩 **[Paramètres des plugins pour les développeurs](../../../developer/architecture/patterns/plugin_settings/index.md)** — Comment un plugin déclare ses paramètres
