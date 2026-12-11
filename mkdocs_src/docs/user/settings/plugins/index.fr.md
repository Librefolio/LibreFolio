# 🧩 Paramètres des plugins

L'onglet **Plugins** regroupe ce que demandent les sources de prix et de taux de change : la clé API d'une source de données payante, une région ou une préférence qui vous est propre. Chaque utilisateur y a accès ; ce que vous pouvez y modifier dépend de [la personne à qui appartient le paramètre](personal-and-instance.md).

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugins"
         alt="L'onglet Plugins : le menu à gauche avec Tous, À configurer et les familles, chacune avec son compteur ; le champ de recherche ; la famille Prix avec les formulaires Borsa Italiana, CoinGecko, CSS Web Scraper, JustETF et Yahoo Finance, chacun avec son badge, ses paramètres et son bloc Appels">
</div>

Ouvrez **Paramètres** (icône d'engrenage dans la barre latérale), puis **Plugins**, après **Préférences** ; sur téléphone, l'onglet avec l'icône de pièce de puzzle. L'icône de livre en haut de l'onglet ouvre ce guide.

---

## 📋 Ce que l'onglet liste {: #what-is-listed }

Chaque plugin qui demande quelque chose, ainsi que chaque plugin qui appelle un service externe, pour son bloc [Appels](calls.md).

Chacun figure sous sa famille, comme **Prix** pour les [fournisseurs de prix](../../assets/providers/index.md), **Taux de change** pour les [fournisseurs de taux de change](../../fx/providers/index.md) et **Imports des courtiers** pour les [plugins d'import de courtier](../../transactions/import/index.md). Une famille qui ne compte aucun plugin de ce type est omise.

Parmi les plugins fournis avec LibreFolio :

| Plugin | Ce qu'il demande |
|---|---|
| **JustETF**, **Borsa Italiana** | Une [préférence de recherche](search-preferences.md) personnelle |
| **CoinGecko** | Une [carte de compte](../coingecko-key.md) (clé API et formule) et quelques paramètres qui lui sont propres |
| **Banxico**, **BOK** (taux de change) | Une clé ; pour Banxico, un jeton |
| **Generic CSV** (import de courtier) | Un **Format des dates** personnel, l'ordre dans lequel le jour, le mois et l'année apparaissent dans vos fichiers ([Format des dates](../../transactions/import/generic-csv.md#day-month-order)) |
| **Yahoo Finance**, la plupart des banques centrales | Rien : uniquement leur bloc **Appels** |

Un plugin ajouté à votre installation peut en demander davantage. Le groupe **Outils** n'apparaît que pour un [Outil](../../tools/index.md) ayant ses propres paramètres, et aucun n'en possède. Lorsqu'aucun plugin ne demande quoi que ce soit, l'onglet affiche *Aucun plugin installé ne demande de paramètres.*

---

## 📚 Dans cette section {: #in-this-section }

| Page | Ce qu'elle couvre |
|---|---|
| 🧾 **[Un plugin, un formulaire](form.md){: #form }** | Enregistrer, abandonner, les messages d'un enregistrement refusé, [Utiliser la valeur par défaut](form.md#use-the-default){: #use-the-default } |
| 👥 **[Paramètres personnels et de toute l'instance](personal-and-instance.md){: #personal-and-instance }** | À qui appartient chaque paramètre, et [les paramètres définis par le serveur](personal-and-instance.md#set-by-the-server){: #set-by-the-server } |
| 🔐 **[Secrets](secrets.md){: #secrets }** | Clés API et jetons : en écriture seule, remplacer, effacer |
| 🚦 **[Configuré ou à configurer](status.md){: #configured }** | Le badge de chaque plugin, et [ce qu'affiche un paramètre en cas de problème](status.md#problems){: #problems } |
| 📊 **[Appels et leurs limites](calls.md){: #calls }** | Le nombre d'appels effectués par un plugin, et les limites définies par un administrateur |
| 🛠️ **[Configurer, depuis un actif](configure.md){: #configure }** | Le même formulaire, ouvert depuis la boîte de dialogue de l'actif ou depuis **Rechercher en ligne** |
| 🔎 **[Préférences de recherche](search-preferences.md){: #search-preferences }** | La devise de JustETF et la langue de Borsa Italiana, et [la 👑 dans les résultats](search-preferences.md#crown){: #crown } |

---

## 🧭 Le menu {: #menu }

À gauche de l'onglet, comme dans **Paramètres globaux**, un menu détermine ce que la page affiche :

- **Tous** : chaque plugin une fois, sous sa famille. Les cartes de paramètres partagés figurent uniquement sous **Partagés** ; un plugin qui en utilise une renvoie vers elle.
- **À configurer** : uniquement les plugins auxquels il manque encore quelque chose. Il apparaît dès qu'un tel plugin existe.
- Une famille : **Prix**, **Change**, **Imports** (les plugins d'import de courtier), **Outils**, **Profil d'actif** et **Partagés** (une carte de paramètres partagée par plusieurs plugins, comme le [compte CoinGecko](../coingecko-key.md)).

Chaque entrée indique le nombre de plugins qu'elle contient ; un point ambre signale une famille comportant un plugin à configurer. Sur téléphone, le menu est la liste **Catégorie** au-dessus de la page. **Ouvrir**, sur la ligne de paramètres partagés d'un plugin, affiche la carte même lorsque le menu la masque.

### 🔎 Recherche {: #search }

Le champ **Rechercher des plugins ou des paramètres** conserve les cartes qui contiennent **chaque mot** que vous saisissez, dans n'importe lequel de leurs textes : le nom et le code, la description, ainsi que les noms et les descriptions des paramètres, dans la langue de la page.

- Les majuscules et les accents n'ont pas d'importance ; l'orthographe compte (*gecko*, et non *geko*).
- Les nombres ne sont jamais recherchés : un compteur ou une limite n'est pas un mot.

!!! example "Deux recherches"

    *swiss* trouve la **Swiss National Bank**, dont la description l'indique (*svizzera* en italien). *gecko daily limit*
    ne trouve que la carte de compte **CoinGecko** : le plugin de prix CoinGecko n'a pas de limite qui lui soit propre.

Les nombres du menu suivent la recherche, et ses entrées restent affichées avec un compteur à 0. Lorsque rien ne correspond, la page l'indique ; au sein d'une famille, un lien permet de rechercher dans toutes les familles.

L'adresse de la page conserve le choix et la recherche, comme dans `…/settings/plugins?family=fx&q=swiss` : ajoutez-la à vos favoris ou envoyez-la, et **Retour** revient au choix précédent. Le lien de la fenêtre *à configurer* ouvre la page sur son plugin.

---

## 🔗 Voir aussi {: #related }

- 🎛️ **[Préférences utilisateur](../preferences.md)** — Langue, devise de base, thème et guides
- ⚙️ **[Vue d'ensemble des paramètres](../index.md)** — Chaque onglet des paramètres
- 📡 **[justETF](../../assets/providers/justetf.md)** et 🇮🇹 **[Borsa Italiana](../../assets/providers/borsa-italiana.md)** — Les deux fournisseurs dotés d'une préférence de recherche
- 🔑 **[Obtenir et définir la clé CoinGecko](../coingecko-key.md)** — Un compte partagé : la clé utilisée par chaque plugin CoinGecko
- 🛠️ **[Paramètres des plugins pour les administrateurs](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings)** — Les variables serveur, la clé de l'instance et le chiffrement des secrets
- 🧩 **[Paramètres des plugins pour les développeurs](../../../developer/architecture/patterns/plugin_settings/index.md)** — Comment un plugin déclare ses paramètres
